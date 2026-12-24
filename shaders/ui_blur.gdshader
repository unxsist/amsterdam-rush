shader_type canvas_item;
// Soft backdrop blur + warm dim behind modal menus.
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float radius = 10.0;
uniform float dim = 0.25;

void fragment() {
	vec2 px = SCREEN_PIXEL_SIZE * radius;
	vec3 acc = vec3(0.0);
	float w = 0.0;
	for (int i = 0; i < 24; i++) {
		float fi = float(i) + 0.5;
		float a = fi * 2.39996;
		vec2 o = vec2(cos(a), sin(a)) * sqrt(fi / 24.0);
		acc += textureLod(screen_tex, SCREEN_UV + o * px, 2.0).rgb;
		w += 1.0;
	}
	vec3 c = acc / w;
	c = mix(c, c * vec3(0.55, 0.47, 0.42), dim);
	COLOR = vec4(c, 1.0);
}
