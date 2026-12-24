shader_type spatial;
render_mode specular_disabled, cull_disabled;

#include "res://shaders/common.gdshaderinc"

// Flag strings across streets. UV.y = 0 at the string, 1 at the flag tip.
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float ph = wpos.x * 0.7 + wpos.z * 0.5;
	float swing = sin(TIME * 2.4 + ph) * 0.5 + sin(TIME * 4.1 + ph * 1.7) * 0.25;
	VERTEX.x += swing * 0.12 * UV.y;
	VERTEX.z += swing * 0.12 * UV.y;
	VERTEX.y += sin(TIME * 1.3 + ph * 0.3) * 0.05;
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 1.0;
	EMISSION = COLOR.rgb * 0.08;
}

void light() {
	float cs = LIGHT_IS_DIRECTIONAL ? cloud_shadow(wpos, TIME) : 1.0;
	vec3 n = dot(NORMAL, LIGHT) < 0.0 ? -NORMAL : NORMAL;   // flags are thin: light both sides
	DIFFUSE_LIGHT += toon_diffuse(n, LIGHT, LIGHT_COLOR, ATTENUATION * cs);
}
