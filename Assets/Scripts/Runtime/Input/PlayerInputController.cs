using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace TurboRush.Input
{
    /// <summary>What a touch at a given screen position does.</summary>
    public enum TouchZone { Left, Right, Pedal }

    /// <summary>
    /// Hold-to-steer with big, forgiving touch zones.
    /// Auto Go on (default): left half of the screen = steer left, right half = steer right (the on-screen arrows sit
    /// in the two bottom corners). Auto Go off (<see cref="Manual"/>): the left half steers (left quarter ◀, second
    /// quarter ▶, matching the two arrows bottom-left) and the whole right half is the gas pedal, so the child can
    /// steer and hold the gas with two thumbs. Nothing held = steering 0 (the motor smooths it back to centre).
    /// Multi-touch safe: the most recently started steering touch wins; any touch on the pedal half gives gas.
    /// Touches that START on a registered UI blocker (pause button) are ignored for their whole lifetime.
    /// Editor/desktop: mouse button or arrow keys/A-D; Up/W is the gas pedal.
    /// </summary>
    public sealed class PlayerInputController : MonoBehaviour
    {
        private readonly List<RectTransform> m_Blockers = new List<RectTransform>(4);
        private readonly HashSet<int> m_IgnoredTouches = new HashSet<int>();
        private readonly HashSet<int> m_ActiveIds = new HashSet<int>();
        private readonly List<int> m_Stale = new List<int>(8);
        private bool m_MouseIgnored;

        /// <summary>When false the controller reports 0 (only the Racing state enables steering).</summary>
        public bool Enabled { get; set; }
        /// <summary>True when Auto Go is off: the right half of the screen becomes the gas pedal.</summary>
        public bool Manual { get; set; }
        /// <summary>Raw steering intent this frame: −1, 0 or +1.</summary>
        public float Steer { get; private set; }
        /// <summary>Gas pedal this frame: 1 held, 0 released. Always 1 when <see cref="Manual"/> is off.</summary>
        public float Throttle { get; private set; } = 1f;
        /// <summary>True while the gas pedal is being pressed (for the on-screen pedal highlight).</summary>
        public bool PedalHeld { get; private set; }
        /// <summary>Optional steering override (automated tests / autopilot). NaN = use real input.</summary>
        public float Override = float.NaN;
        /// <summary>Optional gas override (automated tests / autopilot). NaN = use real input.</summary>
        public float ThrottleOverride = float.NaN;
        public bool AnyInputThisFrame { get; private set; }

        public void RegisterBlocker(RectTransform rect)
        {
            if (rect != null && !m_Blockers.Contains(rect)) m_Blockers.Add(rect);
        }

        public static float SteerFromScreenX(float x, float screenWidth) => x < screenWidth * 0.5f ? -1f : 1f;

        /// <summary>Touch zone for a screen x position (see the class summary for the layouts).</summary>
        public static TouchZone ZoneAt(float x, float screenWidth, bool manual)
        {
            if (!manual) return x < screenWidth * 0.5f ? TouchZone.Left : TouchZone.Right;
            if (x >= screenWidth * 0.5f) return TouchZone.Pedal;
            return x < screenWidth * 0.25f ? TouchZone.Left : TouchZone.Right;
        }

        private bool OverBlocker(Vector2 screenPoint)
        {
            for (int i = 0; i < m_Blockers.Count; i++)
            {
                RectTransform r = m_Blockers[i];
                if (r != null && r.gameObject.activeInHierarchy && RectTransformUtility.RectangleContainsScreenPoint(r, screenPoint, null)) return true;
            }
            return false;
        }

        private void Update()
        {
            float steer = 0f;
            bool pedal = false;
            AnyInputThisFrame = false;
            double newest = double.MinValue;
            bool manual = Manual;

            Touchscreen ts = Touchscreen.current;
            if (ts != null)
            {
                m_ActiveIds.Clear();
                var touches = ts.touches;
                for (int i = 0; i < touches.Count; i++)
                {
                    TouchControl t = touches[i];
                    if (!t.press.isPressed) continue;
                    int id = t.touchId.ReadValue();
                    m_ActiveIds.Add(id);
                    if (m_IgnoredTouches.Contains(id)) continue;
                    if (OverBlocker(t.startPosition.ReadValue())) { m_IgnoredTouches.Add(id); continue; }
                    AnyInputThisFrame = true;
                    TouchZone zone = ZoneAt(t.position.ReadValue().x, Screen.width, manual);
                    if (zone == TouchZone.Pedal) { pedal = true; continue; }
                    double start = t.startTime.ReadValue();
                    if (start >= newest)
                    {
                        newest = start;
                        steer = zone == TouchZone.Left ? -1f : 1f;
                    }
                }
                // Forget ignored touches that have ended (no allocation).
                m_Stale.Clear();
                foreach (int id in m_IgnoredTouches) if (!m_ActiveIds.Contains(id)) m_Stale.Add(id);
                for (int i = 0; i < m_Stale.Count; i++) m_IgnoredTouches.Remove(m_Stale[i]);
            }

            Mouse mouse = Mouse.current;
            if (!AnyInputThisFrame && mouse != null)
            {
                if (mouse.leftButton.wasPressedThisFrame) m_MouseIgnored = OverBlocker(mouse.position.ReadValue());
                if (mouse.leftButton.isPressed && !m_MouseIgnored)
                {
                    AnyInputThisFrame = true;
                    TouchZone zone = ZoneAt(mouse.position.ReadValue().x, Screen.width, manual);
                    if (zone == TouchZone.Pedal) pedal = true;
                    else steer = zone == TouchZone.Left ? -1f : 1f;
                }
            }

            Keyboard kb = Keyboard.current;
            if (kb != null)
            {
                if (steer == 0f)
                {
                    bool l = kb.leftArrowKey.isPressed || kb.aKey.isPressed;
                    bool r = kb.rightArrowKey.isPressed || kb.dKey.isPressed;
                    if (l != r) { steer = l ? -1f : 1f; AnyInputThisFrame = true; }
                }
                if (manual && (kb.upArrowKey.isPressed || kb.wKey.isPressed)) { pedal = true; AnyInputThisFrame = true; }
            }

            if (!float.IsNaN(Override)) steer = Override;
            float throttle = manual ? (pedal ? 1f : 0f) : 1f;
            if (!float.IsNaN(ThrottleOverride)) throttle = Mathf.Clamp01(ThrottleOverride);
            Steer = Enabled ? steer : 0f;
            Throttle = throttle;
            PedalHeld = Enabled && manual && throttle > 0.5f;
        }
    }
}
