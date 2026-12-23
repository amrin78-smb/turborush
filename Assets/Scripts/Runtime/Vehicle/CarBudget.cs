namespace TurboRush.Vehicle
{
    /// <summary>
    /// Triangle budgets for a car model (mirrors Tools/Blender/carkit.py BUDGETS). Only the close-up model (body + wheels)
    /// of a smooth "premium toy" car is larger; the LOD1 used for distant cars stays the same for every car.
    /// </summary>
    public static class CarBudget
    {
        public const int Standard = 3700;
        public const int Detailed = 7400;
        public const int Lod1 = 900;

        public static int Full(bool detailedModel) => detailedModel ? Detailed : Standard;
    }
}
