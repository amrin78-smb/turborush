using UnityEditor;

namespace TurboRush.EditorTools
{
    /// <summary>Import settings for Art/Props/Props.fbx (copied to <see cref="PropBuilder.SourceFolder"/> by Tools/setup.sh).</summary>
    public sealed class PropModelImport : AssetPostprocessor
    {
        private void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(PropBuilder.SourceFolder)) return;
            var mi = (ModelImporter)assetImporter;
            mi.globalScale = 1f;
            mi.useFileScale = true;
            mi.bakeAxisConversion = true;
            mi.preserveHierarchy = true;
            mi.importAnimation = false;
            mi.importCameras = false;
            mi.importLights = false;
            mi.importBlendShapes = false;
            mi.importVisibility = false;
            mi.animationType = ModelImporterAnimationType.None;
            mi.materialImportMode = ModelImporterMaterialImportMode.None;
            mi.meshCompression = ModelImporterMeshCompression.Off;
            mi.isReadable = true;
            mi.weldVertices = true;
            mi.importNormals = ModelImporterNormals.Import;
            mi.addCollider = false;
        }
    }
}
