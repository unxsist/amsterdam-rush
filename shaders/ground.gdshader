shader_type spatial;
render_mode specular_schlick_ggx;

#include "res://shaders/common.gdshaderinc"

// UV.x selects a surface pattern:
// 0 flat, 1 brick road, 2 plaza tiles, 3 grass, 4 sidewalk, 5 cobbles, 6 wood
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float grid_lines(vec2 q, float width) {
	vec2 f = fract(q);
	vec2 d = min(f, 1.0 - f);
	vec2 aa = fwidth(q) * 1.2;
	vec2 l = 1.0 - smoothstep(vec2(width), vec2(width) + aa, d);
	float fade = 1.0 - smoothstep(0.15, 0.45, max(aa.x, aa.y));
	return max(l.x, l.y) * fade;
}

// One rounded paving stone per cell. Returns height 0 (joint) .. 1 (top),
// cell id in `id`. size = cell size in metres, joint = gap, bevel = rounding.
float stone_h(vec2 p, vec2 size, float bond, float joint, float bevel, float irregular, out vec2 id) {
	vec2 q = p / size;
	q.x += step(1.0, mod(floor(q.y), 2.0)) * bond;
	id = floor(q);
	vec2 f = (fract(q) - 0.5) * size;          // metres from cell centre
	vec2 jit = (vec2(hash12(id + 3.1), hash12(id + 7.7)) - 0.5) * irregular;
	vec2 half_s = size * 0.5 - joint * 0.5 - abs(jit) * size * 0.25;
	vec2 o = f - jit * size * 0.15;
	float r = min(bevel, min(half_s.x, half_s.y) * 0.9);
	vec2 d2 = abs(o) - (half_s - r);
	float sd = length(max(d2, 0.0)) + min(max(d2.x, d2.y), 0.0) - r;   // <0 inside
	return clamp(-sd / max(bevel, 0.001), 0.0, 1.0);
}

void paving(vec2 p, vec2 size, float bond, float joint, float bevel, float irregular,
		inout vec3 c, inout vec3 nw, float var_amt) {
	vec2 id;
	vec2 tmp;
	float e = 0.02;
	float h = stone_h(p, size, bond, joint, bevel, irregular, id);
	float hx = stone_h(p + vec2(e, 0.0), size, bond, joint, bevel, irregular, tmp);
	float hz = stone_h(p + vec2(0.0, e), size, bond, joint, bevel, irregular, tmp);
	// Fade the relief out where it would alias (far away).
	float lod = 1.0 - smoothstep(0.08, 0.3, max(fwidth(p.x), fwidth(p.y)) / min(size.x, size.y));
	vec3 bump = normalize(vec3(-(hx - h) / e * 0.035, 1.0, -(hz - h) / e * 0.035));
	nw = normalize(mix(vec3(0.0, 1.0, 0.0), bump, lod));
	float sh = smoothstep(0.0, 1.0, h);
	float r1 = hash12(id);
	float r2 = hash12(id + 11.3);
	c *= mix(1.0 - var_amt, 1.0 + var_amt * 0.6, r1);
	// a few stones in a warmer / cooler tone, like hand-laid cobbles
	c = mix(c, c * vec3(1.05, 0.97, 0.94), step(0.8, r2) * 0.6);
	c *= mix(0.95, 1.02, sh);

	c = mix(c, c * vec3(0.62, 0.6, 0.68), (1.0 - sh) * lod);   // soft joints
}

void fragment() {
	vec3 c = COLOR.rgb;
	float pat = UV.x;
	vec2 p = wpos.xz;
	float n = vnoise(p * 0.35);
	vec3 nw = vec3(0.0, 1.0, 0.0);
	float rough = 0.88;
	if (pat > 0.5 && pat < 1.5) {
		// road: small brick-bond cobbles
		paving(p, vec2(0.9, 0.6), 0.5, 0.06, 0.16, 0.35, c, nw, 0.05);
		c *= mix(0.97, 1.02, n);
	} else if (pat > 1.5 && pat < 2.5) {
		// plaza: big square tiles, worn smooth
		paving(p, vec2(1.2, 1.2), 0.0, 0.05, 0.12, 0.05, c, nw, 0.05);
		rough = 0.62;
	} else if (pat > 2.5 && pat < 3.5) {
		rough = 0.95;
		float g = vnoise(p * 1.7) * 0.6 + vnoise(p * 0.3) * 0.4;
		c *= mix(0.9, 1.08, g);
		float speck = step(0.93, hash12(floor(p * 6.0)));
		c = mix(c, c * 1.15 + vec3(0.03, 0.05, 0.0), speck * 0.5);
	} else if (pat > 3.5 && pat < 4.5) {
		// sidewalk: large slabs
		paving(p, vec2(1.0, 0.75), 0.5, 0.04, 0.1, 0.05, c, nw, 0.04);
	} else if (pat > 4.5 && pat < 5.5) {
		// square setts
		paving(p, vec2(0.7, 0.7), 0.5, 0.06, 0.16, 0.4, c, nw, 0.05);
	} else if (pat > 6.5) {
		rough = 0.95;
		// sand: soft dunes and a few shell specks
		float d = vnoise(p * 0.25) * 0.6 + vnoise(p * 1.3) * 0.4;
		c *= mix(0.94, 1.05, d);
		float speck = step(0.965, hash12(floor(p * 5.0)));
		c = mix(c, vec3(1.0, 0.97, 0.92), speck * 0.6);
	} else if (pat > 5.5) {
		paving(p, vec2(2.0, 0.32), 0.37, 0.025, 0.05, 0.0, c, nw, 0.07);
		rough = 0.7;
	}
	float lum = dot(c, vec3(0.299, 0.587, 0.114));
	c = max(mix(vec3(lum), c, 1.3), vec3(0.0)) * 0.76;
	// Wet streets: darker stones + puddles with ripples and sky sheen.
	vec3 emit = vec3(0.0);
	if (wetness > 0.01 && (pat < 2.5 || (pat > 3.5 && pat < 6.5))) {
		c *= 1.0 - 0.18 * wetness;
		// wet stone: glossy, mirrors the sky and street lights
		rough = mix(rough, 0.3, wetness);
		float pn = vnoise(p * 0.22) * 0.65 + vnoise(p * 0.7 + 3.0) * 0.35;
		float puddle = smoothstep(0.6, 0.66, pn + (1.0 - wetness) * 0.35);
		if (puddle > 0.0) {
			nw = mix(nw, vec3(0.0, 1.0, 0.0), puddle);
			vec2 cell = floor(p * 0.8);
			vec2 f = fract(p * 0.8) - 0.5;
			float t = fract(TIME * 0.9 + hash12(cell));
			float rr = length(f - (vec2(hash12(cell + 1.7), hash12(cell + 4.2)) - 0.5) * 0.5);
			float ripple = (1.0 - smoothstep(0.0, 0.03, abs(rr - t * 0.45))) * (1.0 - t);
			// puddles are mirrors (SSR + sky); ripples break them up
			c = mix(c, c * 0.35, puddle * 0.9);
			rough = mix(rough, 0.03 + ripple * 0.3, puddle);
			nw = normalize(nw + vec3(f.x, 0.0, f.y) * ripple * 0.6 * puddle);
			emit += vec3(0.5, 0.6, 0.7) * ripple * 0.15 * puddle * wetness;
		}
	}
	EMISSION = emit;
	ALBEDO = c;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
}

void light() {
	float cs = LIGHT_IS_DIRECTIONAL ? cloud_shadow(wpos, TIME) : 1.0;
	float att = ATTENUATION * cs;
	DIFFUSE_LIGHT += world_diffuse(NORMAL, LIGHT, LIGHT_COLOR, att);
	SPECULAR_LIGHT += world_specular(NORMAL, LIGHT, VIEW, ALBEDO, ROUGHNESS, 0.0, SPECULAR_AMOUNT, LIGHT_COLOR, att);
}
