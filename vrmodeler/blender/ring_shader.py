UNIFORMS = (("MAT4", "ObjectMatrix"), ("MAT4", "ViewProjectionMatrix"), ("VEC4", "RingCenter"),
            ("VEC4", "RingColor"), ("FLOAT", "DepthBias"),
            ("FLOAT", "Xray"))
VERTEX = """
void main()
{
  vec4 world = ObjectMatrix * vec4(pos, 1.0);
  worldPos = world.xyz;
  maskValue = maskv;
  gl_Position = ViewProjectionMatrix * world;
  gl_Position.z -= DepthBias * gl_Position.w;
}
"""
FRAGMENT = """
void main()
{
  const float core_pixels = 1.6;
  const float halo_pixels = 3.4;
  const float halo_alpha = 0.55;
  const float disc_alpha = 0.6;
  const float mirror_line = 0.6;
  const float mirror_disc = 0.5;
  const float xray_line = 0.6;
  const float soft_edge = 0.7;
  float mirrored = step(RingColor.a, 0.0);
  float dist = distance(worldPos, RingCenter.xyz);
  float pixels = abs(dist - RingCenter.w) / max(fwidth(dist), 1e-7);
  float core = 1.0 - smoothstep(core_pixels - 0.5, core_pixels + 0.5, pixels);
  float edge = 1.0 - smoothstep(halo_pixels - 0.5, halo_pixels + 0.5, pixels);
  float line = max(core, edge * halo_alpha) * mix(1.0, mirror_line, mirrored);
  line *= mix(1.0, xray_line, Xray);
  vec3 line_color = mix(vec3(0.0), RingColor.rgb, core);
  float reach = abs(RingColor.a) * RingCenter.w;
  float fill = 1.0 - smoothstep(soft_edge * reach, reach, dist);
  float disc = fill * disc_alpha * mix(1.0, mirror_disc, mirrored) * (1.0 - Xray);
  float alpha = line + disc * (1.0 - line);
  if (alpha <= 0.002) {
    discard;
  }
  vec3 rgb = (line_color * line + RingColor.rgb * disc * (1.0 - line)) / alpha;
  FragColor = vec4(rgb, alpha);
}
"""
