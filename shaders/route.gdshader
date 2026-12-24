shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// GPS route chevrons on the street. INSTANCE_CUSTOM.x = metres along route,
// .y = fade (0..1). Colour from the multimesh instance colour.
varying vec4 custom;
varying vec4 tint;

void vertex() {
	custom = INSTANCE_CUSTOM;
	tint = COLOR;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;          // x across, y along (-1 = front)
	// chevron: two slanted bars meeting at the front
	float d = abs(p.y + 0.45 - abs(p.x) * 0.9);
	float shape = 1.0 - smoothstep(0.26, 0.34, d);
	shape *= 1.0 - smoothstep(0.8, 0.9, abs(p.x));
	float border = 1.0 - smoothstep(0.38, 0.46, d);
	border *= 1.0 - smoothstep(0.86, 0.96, abs(p.x));
	float wave = 0.55 + 0.45 * smoothstep(0.2, 1.0, sin(custom.x * 0.55 - TIME * 7.0));
	vec3 c = mix(vec3(0.7, 0.88, 1.0), tint.rgb, shape);
	ALBEDO = c * mix(0.9, 1.6, wave);   // HDR peaks bloom like the concept arrows
	ALPHA = border * custom.y * mix(0.55, 1.0, wave);
}
