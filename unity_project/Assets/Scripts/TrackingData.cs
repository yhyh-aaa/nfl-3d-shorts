using UnityEngine;

namespace Nfl3d
{
    // 02_tracking.json과 1:1 대응. Newtonsoft가 이름으로 매핑하므로 필드명은 JSON 키 그대로 둔다.
    public class TrackingData
    {
        public string episode_id;
        public Teams teams;
        public RosterEntry[] roster;
        public Events events;
        public Frame[] frames;

        public class Teams { public Team offense; public Team defense; }
        public class Team { public string abbr; public string primary_color_hex; }
        public class RosterEntry { public int id; public string team; public string position; public int jersey; public float height_m; }
        public class Events { public int snap_frame; public int? release_frame; public int? catch_frame; public int end_frame; }
        public class Frame { public int frame; public float time_sec; public Ball ball; public PlayerPoint[] players; }
        public class Ball { public float x; public float y; public float z; }
        public class PlayerPoint { public int id; public float x; public float y; }
    }

    // CONTEXT.md 2장: 필드 좌표(yd) -> Unity 좌표(m)
    public static class FieldSpace
    {
        public const float YardToMeter = 0.9144f;
        public const float WidthYd = 53.3f;

        // 필드 폭을 뒤집어야 공격 방향(+Z)을 볼 때 좌우가 실제 플레이와 같다.
        public static Vector3 ToUnity(float x, float y, float z = 0f) =>
            new Vector3((WidthYd - y) * YardToMeter, z * YardToMeter, x * YardToMeter);
    }
}
