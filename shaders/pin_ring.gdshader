shader_type spatial;
render_mode unshaded, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled, blend_mix;

// Cooking progress ring around a floating pin (billboarded quad).
uniform vec4 color : source_color = vec4(1.0, 0.5, 0.0, 1.0);
uniform float progress = 0.0;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.x, -p.y) / 6.28318 + 0.5;   // 0 at top, clockwise
	float band = smoothstep(0.98, 0.94, r) * smoothstep(0.74, 0.78, r);
	float fill = step(a, progress);
	vec3 track = vec3(1.0);
	ALBEDO = mix(track, color.rgb, fill);
	ALPHA = band * mix(0.85, 1.0, fill);
}
