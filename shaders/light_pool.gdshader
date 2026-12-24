shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

// Fake light pool on the ground under lamps; only visible at night.
global uniform float night_factor;
global uniform float dusk;
uniform vec4 color : source_color = vec4(1.0, 0.78, 0.45, 1.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = pow(clamp(1.0 - r, 0.0, 1.0), 1.8);
	ALBEDO = color.rgb * COLOR.rgb;
	ALPHA = a * max(night_factor, dusk * 0.5) * 0.55 * COLOR.a;
}
