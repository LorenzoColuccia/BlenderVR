UNIFORMS = (("MAT4", "ObjectMatrix"), ("MAT4", "ViewProjectionMatrix"), ("VEC4", "CutPlane"),
            ("FLOAT", "CutWidth"), ("FLOAT", "CutEnabled"), ("FLOAT", "MaskStrength"),
            ("FLOAT", "DepthBias"))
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
  vec4 color = vec4(0.0, 0.0, 0.0, MaskStrength * maskValue);
  if (CutEnabled > 0.5) {
    float side = dot(worldPos, CutPlane.xyz) - CutPlane.w;
    float pixel = max(fwidth(side), 1e-6);
    float core = max(CutWidth, 2.0 * pixel);
    float away = abs(side);
    float line = 1.0 - smoothstep(core, core + 1.5 * pixel, away);
    float glow = 1.0 - smoothstep(0.0, core * 7.0 + 14.0 * pixel, away);
    bool armed = CutEnabled > 1.5;
    vec4 tint = armed ? vec4(1.0, 0.15, 0.15, 0.3) : vec4(1.0, 0.2, 0.2, 0.16);
    if (side > 0.0) {
      color = vec4(mix(color.rgb, tint.rgb, tint.a), 1.0 - (1.0 - color.a) * (1.0 - tint.a));
    }
    vec3 band = armed ? vec3(1.0, 0.5, 0.12) : vec3(1.0, 0.85, 0.15);
    float strength = max(line, pow(glow, 1.6) * 0.6);
    color = vec4(mix(color.rgb, band, strength), max(color.a, strength));
  }
  if (color.a <= 0.002) {
    discard;
  }
  FragColor = color;
}
"""
