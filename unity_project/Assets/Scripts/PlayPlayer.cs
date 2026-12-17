using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Unity.Cinemachine;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Nfl3d
{
    // 02_tracking.json 재생기. Space 재생/일시정지, Tab 또는 1/2 카메라 전환, R 리셋
    public class PlayPlayer : MonoBehaviour
    {
        const float CapsuleHeight = 2f; // Unity 기본 캡슐 높이 (m)
        const float BodyWidth = 0.6f;
        const float EyeHeightRatio = 0.92f; // CONTEXT.md 3장

        [Tooltip("episodes/ 아래 폴더 이름")]
        public string episodeFolder = "test_01";
        [Range(0f, 2f)] public float timeScale = 1f;
        public CinemachineCamera topCamera;
        public CinemachineCamera povCamera;

        float[] times;
        Vector3[] ballPositions;
        Vector3[][] playerPositions; // [프레임][로스터 순서]
        Transform[] players;
        Transform ball;
        int qbIndex;
        float qbEyeHeight;
        Vector3 povAim;
        float time;
        bool playing;

        void Start()
        {
            // shortcut: 에디터 전용 경로(저장소의 episodes/), 빌드해서 실행하게 되면 StreamingAssets로 옮긴다
            string path = Path.GetFullPath(Path.Combine(
                Application.dataPath, "..", "..", "episodes", episodeFolder, "02_tracking.json"));
            try
            {
                Load(JsonConvert.DeserializeObject<TrackingData>(File.ReadAllText(path)));
            }
            catch (Exception e)
            {
                Debug.LogError($"[NFL 3D] 트래킹 로드 실패: {path}\n{e}");
                enabled = false;
                return;
            }
            ShowPov(false);
            Apply();
            playing = true;
            Debug.Log($"[NFL 3D] {path} 로드 완료. Space 재생/일시정지, Tab 또는 1/2 카메라 전환, R 리셋");
        }

        void Load(TrackingData data)
        {
            times = data.frames.Select(f => f.time_sec).ToArray();
            ballPositions = data.frames.Select(f => FieldSpace.ToUnity(f.ball.x, f.ball.y, f.ball.z)).ToArray();
            playerPositions = data.frames.Select(f =>
            {
                var byId = f.players.ToDictionary(p => p.id);
                return data.roster.Select(r => FieldSpace.ToUnity(byId[r.id].x, byId[r.id].y)).ToArray();
            }).ToArray();

            qbIndex = Array.FindIndex(data.roster, r => r.position == "QB");
            if (qbIndex < 0) throw new InvalidDataException("roster에 QB가 없습니다.");
            qbEyeHeight = data.roster[qbIndex].height_m * EyeHeightRatio;

            Color offense = ParseColor(data.teams.offense.primary_color_hex);
            Color defense = ParseColor(data.teams.defense.primary_color_hex);
            players = data.roster.Select(r => SpawnPlayer(r, r.team == "OFF" ? offense : defense)).ToArray();

            ball = Shapes.Primitive(PrimitiveType.Sphere, "Ball", transform, new Color(0.85f, 0.45f, 0.1f)).transform;
            ball.localScale = Vector3.one * 0.35f; // 탑뷰에서 보이도록 실제 공보다 크게

            // 탑뷰는 스냅 지점 10yd 앞을 내려다보고, POV는 패스 도착 지점(없으면 정면)을 바라본다.
            int snap = Array.FindIndex(data.frames, f => f.frame == data.events.snap_frame);
            topCamera.transform.SetPositionAndRotation(
                new Vector3(FieldSpace.ToUnity(0f, 26.65f).x, 65f, ballPositions[snap].z + 10f * FieldSpace.YardToMeter),
                Quaternion.Euler(90f, 0f, 0f));
            int aim = data.events.catch_frame.HasValue
                ? Array.FindIndex(data.frames, f => f.frame == data.events.catch_frame.Value) : -1;
            povAim = aim >= 0 ? ballPositions[aim] : playerPositions[snap][qbIndex] + Vector3.forward * 40f;
            povAim.y = qbEyeHeight;
        }

        Transform SpawnPlayer(TrackingData.RosterEntry entry, Color color)
        {
            var root = new GameObject($"{entry.team} {entry.position} #{entry.jersey}").transform;
            root.SetParent(transform, false);
            // 공격은 +Z, 수비는 -Z를 바라본다
            root.localRotation = Quaternion.Euler(0f, entry.team == "OFF" ? 0f : 180f, 0f);

            var body = Shapes.Primitive(PrimitiveType.Capsule, "Body", root, color).transform;
            body.localScale = new Vector3(BodyWidth, entry.height_m / CapsuleHeight, BodyWidth);
            body.localPosition = Vector3.up * entry.height_m / 2f;

            float chest = entry.height_m * 0.68f, offset = BodyWidth / 2f + 0.01f;
            var back = Shapes.Number("Back Number", root, entry.jersey, 0.35f, Color.white).transform;
            back.localPosition = new Vector3(0f, chest, -offset);
            var front = Shapes.Number("Front Number", root, entry.jersey, 0.35f, Color.white).transform;
            front.localPosition = new Vector3(0f, chest, offset);
            front.localRotation = Quaternion.Euler(0f, 180f, 0f);

            // 탑뷰 전용 번호. 윗면만 렌더링되므로 POV 눈높이에서는 보이지 않는다.
            var top = Shapes.Number("Top Number", root, entry.jersey, 1.1f, Color.white).transform;
            top.localPosition = Vector3.up * (entry.height_m + 0.3f);
            top.rotation = Quaternion.Euler(90f, 0f, 0f);
            return root;
        }

        static Color ParseColor(string hex) =>
            ColorUtility.TryParseHtmlString(hex, out var color) ? color : throw new FormatException($"잘못된 색상: {hex}");

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard != null)
            {
                if (keyboard.spaceKey.wasPressedThisFrame)
                {
                    if (time >= times[^1]) time = times[0]; // 끝에서 누르면 처음부터
                    playing = !playing;
                }
                if (keyboard.rKey.wasPressedThisFrame) { time = times[0]; playing = false; }
                if (keyboard.tabKey.wasPressedThisFrame) ShowPov(povCamera.Priority.Value == 0);
                if (keyboard.digit1Key.wasPressedThisFrame) ShowPov(false);
                if (keyboard.digit2Key.wasPressedThisFrame) ShowPov(true);
            }

            if (playing)
            {
                time = Mathf.Min(time + Time.deltaTime * timeScale, times[^1]);
                if (time >= times[^1]) playing = false;
            }
            Apply();
        }

        void ShowPov(bool pov)
        {
            topCamera.Priority = pov ? 0 : 10;
            povCamera.Priority = pov ? 10 : 0;
        }

        void Apply()
        {
            int b = Array.FindIndex(times, t => t > time);
            if (b < 0) b = times.Length - 1;
            int a = Mathf.Max(b - 1, 0);
            float u = Mathf.InverseLerp(times[a], times[b], time);

            for (int i = 0; i < players.Length; i++)
                players[i].position = Vector3.Lerp(playerPositions[a][i], playerPositions[b][i], u);
            ball.position = Vector3.Lerp(ballPositions[a], ballPositions[b], u);

            Vector3 eye = players[qbIndex].position + Vector3.up * qbEyeHeight;
            povCamera.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(povAim - eye));
        }
    }
}
