shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Animated dashed ring on the ground marking a pickup / drop-off zone.
uniform vec4 color : source_color = vec4(1.0, 0.5, 0.0, 1.0);
uniform float progress = 0.0;  // fills the inner disc (handover / swap)
uniform float pulse = 1.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float t = TIME;
	float ring_r = 0.86 + sin(t * 3.0) * 0.03 * pulse;
	float ring = smoothstep(0.1, 0.0, abs(r - ring_r) - 0.03);
	float dashes = step(0.0, sin(a * 10.0 + t * 2.0));
	float inner = smoothstep(0.82, 0.78, r) * 0.18;
	float fill = step(a / 6.2831 + 0.5, progress) * smoothstep(0.75, 0.7, r) * 0.55;
	float alpha = ring * mix(0.55, 1.0, dashes) + inner + fill;
	ALBEDO = mix(color.rgb, vec3(1.0), ring * dashes * 0.35);
	ALPHA = clamp(alpha, 0.0, 1.0) * color.a;
}
