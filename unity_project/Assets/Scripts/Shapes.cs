using System.Collections.Generic;
using UnityEngine;

namespace Nfl3d
{
    // 기본 도형과 사각형 메시(야드라인, 7세그먼트 숫자) 생성 헬퍼
    public static class Shapes
    {
        // 0~9의 켜지는 세그먼트 (a=위, b=우상, c=우하, d=아래, e=좌하, f=좌상, g=가운데)
        static readonly string[] Segments =
            { "abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg" };

        public static GameObject Primitive(PrimitiveType type, string name, Transform parent, Color color)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            var renderer = go.GetComponent<Renderer>();
            renderer.sharedMaterial = new Material(renderer.sharedMaterial) { color = color };
            return go;
        }

        // 로컬 XY 평면의 사각형 묶음. Unity Quad처럼 로컬 -Z 쪽에서만 보인다.
        public static GameObject Rects(string name, Transform parent, List<Rect> rects, Color color)
        {
            var vertices = new List<Vector3>();
            var triangles = new List<int>();
            foreach (var r in rects)
            {
                int i = vertices.Count;
                vertices.Add(new Vector3(r.xMin, r.yMin));
                vertices.Add(new Vector3(r.xMin, r.yMax));
                vertices.Add(new Vector3(r.xMax, r.yMax));
                vertices.Add(new Vector3(r.xMax, r.yMin));
                triangles.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }

            var mesh = new Mesh { name = name };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();

            var go = Primitive(PrimitiveType.Quad, name, parent, color);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            go.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        // 원점 중심의 숫자
        public static GameObject Number(string name, Transform parent, int number, float height, Color color)
        {
            string text = number.ToString();
            float width = height * 0.5f, stroke = height * 0.15f, advance = width + stroke;
            float left = -(text.Length * advance - stroke) / 2f, bottom = -height / 2f;
            float half = (height + stroke) / 2f;
            var rects = new List<Rect>();

            for (int i = 0; i < text.Length; i++)
            {
                float x = left + i * advance, right = x + width - stroke, mid = bottom + height - half;
                foreach (char segment in Segments[text[i] - '0'])
                {
                    switch (segment)
                    {
                        case 'a': rects.Add(new Rect(x, bottom + height - stroke, width, stroke)); break;
                        case 'b': rects.Add(new Rect(right, mid, stroke, half)); break;
                        case 'c': rects.Add(new Rect(right, bottom, stroke, half)); break;
                        case 'd': rects.Add(new Rect(x, bottom, width, stroke)); break;
                        case 'e': rects.Add(new Rect(x, bottom, stroke, half)); break;
                        case 'f': rects.Add(new Rect(x, mid, stroke, half)); break;
                        case 'g': rects.Add(new Rect(x, mid, width, stroke)); break;
                    }
                }
            }
            return Rects(name, parent, rects, color);
        }
    }
}
