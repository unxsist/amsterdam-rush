shader_type spatial;
render_mode specular_schlick_ggx;

#include "res://shaders/common.gdshaderinc"

// Canal / sea water. Opaque and glossy so screen-space reflections mirror the
// houses, boats and sky; animated wave normals break the mirror up, the sun
// leaves glints, quay edges get a soft foam line.
// UV.x = distance to the nearest quay wall in metres.
uniform vec3 deep_color : source_color = vec3(0.10, 0.33, 0.40);
uniform vec3 shallow_color : source_color = vec3(0.24, 0.55, 0.58);
uniform vec3 foam_color : source_color = vec3(0.93, 0.98, 0.96);
uniform float wave_strength = 1.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += sin(TIME * 1.3 + wpos.x * 0.35 + wpos.z * 0.2) * 0.04;
}

// Gradient of a few travelling waves (analytic) plus fine noise ripples.
vec2 wave_grad(vec2 p, float t) {
	vec2 g = vec2(0.0);
	const int N = 4;
	vec2 dirs[4] = vec2[4](vec2(0.8, 0.6), vec2(-0.5, 0.86), vec2(0.97, -0.24), vec2(-0.3, -0.95));
	float freq[4] = float[4](0.55, 0.9, 1.6, 2.7);
	float amp[4] = float[4](0.11, 0.06, 0.035, 0.018);
	float spd[4] = float[4](0.9, 1.2, 1.7, 2.3);
	for (int i = 0; i < N; i++) {
		float ph = dot(dirs[i], p) * freq[i] + t * spd[i];
		g += dirs[i] * cos(ph) * freq[i] * amp[i];
	}
	// fine chop
	float e = 0.15;
	vec2 q = p * 1.8 + vec2(t * 0.35, t * 0.2);
	float n0 = vnoise(q);
	g += vec2(vnoise(q + vec2(e, 0.0)) - n0, vnoise(q + vec2(0.0, e)) - n0) / e * 0.05;
	return g;
}

void fragment() {
	vec2 p = wpos.xz;
	float edge = UV.x;
	float t = TIME;
	float wob = vnoise(p * 0.6 + vec2(t * 0.3, t * 0.1));

	vec2 g = wave_grad(p, t) * wave_strength * (1.0 + wetness * 0.6);
	// Rain: rings on the water.
	if (wetness > 0.05) {
		vec2 cell = floor(p * 0.9);
		vec2 f = fract(p * 0.9) - 0.5;
		float tt = fract(t * 1.1 + hash12(cell));
		vec2 c0 = (vec2(hash12(cell + 1.7), hash12(cell + 4.2)) - 0.5) * 0.5;
		float rr = length(f - c0);
		float ring = (1.0 - smoothstep(0.0, 0.05, abs(rr - tt * 0.45))) * (1.0 - tt);
		g += normalize(f - c0 + 1e-4) * ring * 0.5 * wetness;
	}
	vec3 nw = normalize(vec3(-g.x, 1.0, -g.y));

	vec3 col = mix(shallow_color, deep_color, smoothstep(0.3, 4.5, edge + wob * 0.6));
	// slightly lighter where waves face the sky (reads as volume)
	col *= mix(0.92, 1.08, clamp(nw.y * 4.0 - 3.0, 0.0, 1.0));
	float foam_w = 0.35 + 0.18 * sin(p.x * 1.7 + p.y * 1.3 + t * 2.2) + wob * 0.2;
	float foam = 1.0 - smoothstep(foam_w * 0.6, foam_w, edge);
	col = mix(col, foam_color, foam * 0.85);

	ALBEDO = col;
	ROUGHNESS = mix(0.035, 0.6, foam);
	SPECULAR = 0.6;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(nw, vec3(0.0, 1.0, 0.0), foam), 0.0)).xyz);
	// night: city lights shimmer on the water
	float band = sin(p.x * 0.85 + t * 1.1 + sin(p.y * 0.7 + t * 0.5) * 1.6) * sin(p.y * 1.05 - t * 0.9);
	float sparkle = smoothstep(0.88, 0.99, band) * (0.6 + 0.4 * vnoise(p * 2.0 + t));
	EMISSION = vec3(0.9, 0.75, 0.5) * sparkle * night_factor * 0.25;
}
