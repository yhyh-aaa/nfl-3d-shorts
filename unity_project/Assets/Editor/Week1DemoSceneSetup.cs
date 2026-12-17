using System.IO;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Nfl3d.EditorTools
{
    public static class Week1DemoSceneSetup
    {
        const string ScenePath = "Assets/Scenes/Week1Demo.unity";
        const string MenuPath = "Tools/NFL 3D/Setup Week 1 Demo Scene";

        [MenuItem(MenuPath, true)]
        static bool CanSetup() => !EditorApplication.isPlayingOrWillChangePlaymode;

        [MenuItem(MenuPath)]
        static void Setup()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (File.Exists(ScenePath) && !EditorUtility.DisplayDialog("NFL 3D",
                    $"{ScenePath}을 새로 만듭니다. 이 씬에서 직접 수정한 내용은 사라집니다.", "새로 만들기", "취소")) return;

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.5f, 0.5f, 0.5f);

            FieldBuilder.Build();

            var light = new GameObject("Directional Light").AddComponent<Light>();
            light.type = LightType.Directional;
            light.shadows = LightShadows.Soft;
            light.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

            var cameraObject = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener), typeof(CinemachineBrain));
            cameraObject.tag = "MainCamera";
            var camera = cameraObject.GetComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.05f, 0.07f, 0.12f);
            cameraObject.GetComponent<CinemachineBrain>().DefaultBlend =
                new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut, 0.8f);

            // 위치와 회전은 재생기가 트래킹 데이터로 정한다.
            var player = new GameObject("Play Player").AddComponent<PlayPlayer>();
            player.topCamera = CreateCamera("CM all22_top", 60f, 10);
            player.povCamera = CreateCamera("CM pov_qb", 85f, 0);
            player.topCamera.transform.SetPositionAndRotation(
                FieldSpace.ToUnity(70f, 26.65f) + Vector3.up * 65f, Quaternion.Euler(90f, 0f, 0f));

            Selection.activeGameObject = player.gameObject;
            if (EditorSceneManager.SaveScene(scene, ScenePath))
                Debug.Log($"[NFL 3D] {ScenePath} 생성 완료. Play를 누르세요.");
            else
                Debug.LogError($"[NFL 3D] {ScenePath} 저장 실패");
        }

        static CinemachineCamera CreateCamera(string name, float fieldOfView, int priority)
        {
            var camera = new GameObject(name).AddComponent<CinemachineCamera>();
            camera.Lens.FieldOfView = fieldOfView;
            camera.Priority = priority;
            return camera;
        }
    }
}
