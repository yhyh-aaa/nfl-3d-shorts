using System.Collections.Generic;
using UnityEngine;

namespace Nfl3d
{
    // 120 x 53.3yd 필드 평면, 야드라인, 해시마크, 야드 숫자를 생성한다.
    public static class FieldBuilder
    {
        const float LengthYd = 120f, WidthYd = FieldSpace.WidthYd;
        const float HashYd = 23.58f; // 사이드라인에서 NFL 해시마크까지 70'9"
        static readonly Color Turf = new Color(0.16f, 0.42f, 0.18f);
        static readonly Color EndZone = new Color(0.10f, 0.28f, 0.13f);
        static readonly Quaternion Flat = Quaternion.Euler(90f, 0f, 0f); // 로컬 XY -> 지면 XZ, 윗면이 보이는 방향

        public static GameObject Build()
        {
            var root = new GameObject("Field");
            Surface("Turf", root.transform, 10f, 110f, Turf);
            Surface("End Zone (Offense)", root.transform, 0f, 10f, EndZone);
            Surface("End Zone (Defense)", root.transform, 110f, 120f, EndZone);

            var lines = new List<Rect>();
            for (int x = 10; x <= 110; x += 5)
                AddMark(lines, x, WidthYd / 2f, x == 10 || x == 110 ? 0.22f : 0.11f, WidthYd);
            for (int x = 11; x < 110; x++)
            {
                if (x % 5 == 0) continue;
                foreach (float y in new[] { 1f, HashYd, WidthYd - HashYd, WidthYd - 1f })
                    AddMark(lines, x, y, 0.11f, 0.67f);
            }
            foreach (float y in new[] { 0f, WidthYd }) AddMark(lines, LengthYd / 2f, y, LengthYd, 0.2f);
            foreach (float x in new[] { 0f, LengthYd }) AddMark(lines, x, WidthYd / 2f, 0.2f, WidthYd);
            Lay(Shapes.Rects("Lines", root.transform, lines, Color.white), Vector3.zero);

            for (int x = 20; x <= 100; x += 10)
            {
                int label = Mathf.Min(x - 10, 110 - x);
                foreach (float y in new[] { 13f, WidthYd - 13f })
                    Lay(Shapes.Number($"Number {label}", root.transform, label, 1.8f, Color.white),
                        FieldSpace.ToUnity(x + 1.5f, y));
            }
            return root;
        }

        static void Surface(string name, Transform parent, float fromX, float toX, Color color)
        {
            var go = Shapes.Primitive(PrimitiveType.Quad, name, parent, color);
            go.transform.localPosition = FieldSpace.ToUnity((fromX + toX) / 2f, WidthYd / 2f);
            go.transform.localRotation = Flat;
            go.transform.localScale = new Vector3(WidthYd, toX - fromX, 1f) * FieldSpace.YardToMeter;
        }

        // 필드 (x, y) 중심의 흰 사각형. lengthX = 필드 길이 방향, lengthY = 필드 폭 방향 (yd)
        static void AddMark(List<Rect> lines, float x, float y, float lengthX, float lengthY)
        {
            const float m = FieldSpace.YardToMeter;
            Vector3 center = FieldSpace.ToUnity(x, y);
            lines.Add(new Rect(center.x - lengthY * m / 2f, center.z - lengthX * m / 2f, lengthY * m, lengthX * m));
        }

        static void Lay(GameObject go, Vector3 position)
        {
            go.transform.localPosition = position + Vector3.up * 0.02f; // 잔디와 z-fighting 방지
            go.transform.localRotation = Flat;
        }
    }
}
