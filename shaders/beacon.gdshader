shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

// Soft light column above a delivery address, visible from afar.
uniform vec4 color : source_color = vec4(1.0, 0.5, 0.0, 1.0);

void fragment() {
	float h = UV.y;
	float edge = pow(1.0 - abs(UV.x * 2.0 - 1.0), 1.5);
	float a = (1.0 - h) * 0.45 * edge;
	a *= 0.75 + 0.25 * sin(TIME * 3.0 - h * 12.0);
	ALBEDO = color.rgb;
	ALPHA = a;
}
