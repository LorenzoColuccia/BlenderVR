UNIFORMS = (("MAT4", "ModelViewProjection"), ("VEC4", "LensCenter"), ("VEC4", "LineColor"),
            ("VEC2", "ViewportSize"), ("FLOAT", "LineWidth"), ("FLOAT", "DepthBias"))
VERTEX = """
void main()
{
  vec4 clip_a = ModelViewProjection * vec4(posA, 1.0);
  vec4 clip_b = ModelViewProjection * vec4(posB, 1.0);
  localPos = mix(posA, posB, corner.x);
  across = 0.0;
  edgePixels = 0.0;
  if (clip_a.w < 1e-4 || clip_b.w < 1e-4) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
  vec2 screen_a = clip_a.xy / clip_a.w * 0.5 * ViewportSize;
  vec2 screen_b = clip_b.xy / clip_b.w * 0.5 * ViewportSize;
  vec2 along = screen_b - screen_a;
  float span = length(along);
  vec2 direction = span > 1e-4 ? along / span : vec2(1.0, 0.0);
  float half_quad = 0.5 * LineWidth + 0.5;
  vec2 push = vec2(-direction.y, direction.x) * corner.y * half_quad
            + direction * (corner.x * 2.0 - 1.0) * half_quad;
  vec4 clip = mix(clip_a, clip_b, corner.x);
  clip.xy += push * 2.0 / ViewportSize * clip.w;
  across = corner.y * half_quad;
  edgePixels = span;
  gl_Position = clip;
  gl_Position.z -= DepthBias * gl_Position.w;
}
"""
FRAGMENT = """
void main()
{
  float dist = distance(localPos, LensCenter.xyz);
  float inside = 1.0 - smoothstep(LensCenter.w * 0.6, LensCenter.w, dist);
  float body = 1.0 - smoothstep(0.5 * LineWidth - 0.5, 0.5 * LineWidth + 0.5, abs(across));
  float seen = smoothstep(2.0, 6.0, edgePixels);
  float alpha = LineColor.a * inside * body * seen;
  if (alpha <= 0.004) {
    discard;
  }
  FragColor = vec4(LineColor.rgb, alpha);
}
"""
