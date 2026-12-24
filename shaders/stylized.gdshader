shader_type spatial;
render_mode specular_schlick_ggx;

#include "res://shaders/common.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform float fade_enabled = 0.0;
uniform float window_glow = 0.0;   // building glass: lit windows at night
uniform float lamp_glow = 0.0;     // bulbs: glow at night
uniform float sway = 0.0;          // foliage wind
uniform float rim = 0.08;
uniform float emission_day = 0.0;  // always-on glow (pins, signs)
// Surface finish (see Mats.SURFACES): matte paint by default.
uniform float roughness = 0.82;
uniform float metallic = 0.0;
uniform float spec = 0.22;
uniform float transmit = 0.0;      // sunlight through leaves
// Instanced crowds (MultiMesh): -1 = normal (albedo * vertex colour),
// -2 = instanced but untinted, 0 = instance colour, 1 = instance custom,
// 2 = skin palette[colour.a], 3 = hair palette[custom.a]
uniform int tint_slot = -1;
uniform float brick = 0.0;         // wall brick pattern (buildings)
uniform float tiles = 0.0;         // roof tile rows
uniform vec3 skin_pal[8];
uniform vec3 hair_pal[8];

varying vec3 wpos;
varying vec3 inst_col;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (tint_slot == -1) {
		inst_col = COLOR.rgb;
	} else if (tint_slot == 0) {
		inst_col = COLOR.rgb;
	} else if (tint_slot == 1) {
		inst_col = INSTANCE_CUSTOM.rgb;
	} else if (tint_slot == 2) {
		inst_col = skin_pal[clamp(int(round(COLOR.a * 7.0)), 0, 7)];
	} else if (tint_slot == 3) {
		inst_col = hair_pal[clamp(int(round(INSTANCE_CUSTOM.a * 7.0)), 0, 7)];
	} else {
		inst_col = vec3(1.0);
	}
	if (sway > 0.0) {
		float h = max(wpos.y - 1.2, 0.0);
		float ph = wpos.x * 0.31 + wpos.z * 0.23;
		float gust = 1.0 + wind * (2.5 + 1.5 * sin(TIME * 0.7 + ph * 0.2));
		vec3 w = vec3(sin(TIME * (1.6 + wind * 1.5) + ph), 0.0, cos(TIME * 1.25 + ph * 1.3)) * 0.035 * h * sway * gust;
		VERTEX += inverse(mat3(MODEL_MATRIX)) * w;
	}
}

void fragment() {
	float cut_rim = 0.0;
	if (fade_enabled > 0.5) {
		if (cutout(wpos, VERTEX, VIEW_MATRIX, PROJECTION_MATRIX, cut_rim) > 0.5) {
			discard;
		}
	}
	vec3 base = albedo.rgb * inst_col;
	// Cartoon pop: richer base colours (lighting stays soft/low-contrast).
	float lum = dot(base, vec3(0.299, 0.587, 0.114));
	base = max(mix(vec3(lum), base, 1.35), vec3(0.0));
	vec3 wn = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	// Rain: everything gets a little darker and richer, tops glisten.
	base *= 1.0 - wetness * 0.12;
	// Contact darkening at the foot of walls, sky fill on top faces.
	if (fade_enabled > 0.5) {
		base *= mix(0.78, 1.0, smoothstep(0.0, 1.6, wpos.y));
	}
	vec3 an = abs(wn);
	if (brick > 0.0 && an.y < 0.5) {
		vec2 q = (an.x > an.z) ? wpos.zy : wpos.xy;
		q *= vec2(2.6, 5.6);
		q.x += step(1.0, mod(floor(q.y), 2.0)) * 0.5;
		vec2 f = fract(q);
		vec2 d = min(f, 1.0 - f) * vec2(2.0, 1.0);
		float aa = clamp(1.0 - max(fwidth(q.x), fwidth(q.y)) * 2.5, 0.0, 1.0);
		float mortar = 1.0 - smoothstep(0.04, 0.1, min(d.x, d.y));
		float jit = hash12(floor(q));
		base *= mix(1.0, mix(0.9, 1.07, jit), aa * brick);
		base = mix(base, base * 0.74 + vec3(0.02), mortar * aa * brick * 0.9);
	}
	if (tiles > 0.0 && an.y > 0.25 && an.y < 0.97) {
		float row = wpos.y * 4.2;
		float t = fract(row);
		vec2 hz = normalize(wn.xz + 1e-4);
		float along = dot(wpos.xz, vec2(-hz.y, hz.x)) * 2.4 + step(1.0, mod(floor(row), 2.0)) * 0.5;
		float seam = 1.0 - smoothstep(0.0, 0.08, min(fract(along), 1.0 - fract(along)));
		float aa = clamp(1.0 - fwidth(row) * 3.0, 0.0, 1.0);
		base *= mix(1.0, mix(0.8, 1.05, smoothstep(0.0, 0.35, t)) * (1.0 - seam * 0.18), aa * tiles);
		base *= mix(1.0, mix(0.94, 1.05, hash12(vec2(floor(row), floor(along)))), aa * tiles);
	}
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 emit = vec3(0.0);
	float rough = roughness;
	if (window_glow > 0.0) {
		vec3 cell = floor(wpos * vec3(0.75, 0.42, 0.75));
		float lit = step(hash13(cell + 17.0), 0.62);
		// Glass: a deep tint so the sky and street reflect in it; a few panes
		// with curtains drawn read a bit lighter.
		vec3 day = mix(base * 0.45, vec3(0.30, 0.38, 0.44), 0.35) * mix(0.85, 1.25, hash13(cell + 3.0));
		vec3 warm = mix(vec3(1.0, 0.72, 0.38), vec3(1.0, 0.86, 0.6), hash13(cell));
		float glow = max(night_factor * 1.4, dusk * 0.55);
		base = mix(day, base * 0.55, max(night_factor, dusk * 0.5));
		emit += warm * lit * glow * window_glow;
	}
	if (lamp_glow > 0.0) {
		emit += mix(vec3(1.0, 0.85, 0.55), albedo.rgb, 0.3) * max(night_factor, dusk * 0.75) * lamp_glow;
	}
	emit += base * emission_day;
	emit += vec3(1.0, 0.96, 0.9) * fres * rim * 0.5 * (1.0 - night_factor * 0.7);
	emit += vec3(1.0, 0.85, 0.6) * cut_rim * 0.6;
	// Rain: up-facing surfaces turn glossy and pick up reflections.
	rough = mix(rough, min(rough, 0.18), wetness * smoothstep(0.3, 0.9, wn.y));
	ALBEDO = base;
	ROUGHNESS = rough;
	METALLIC = metallic;
	SPECULAR = spec;
	EMISSION = emit;
}

void light() {
	float cs = LIGHT_IS_DIRECTIONAL ? cloud_shadow(wpos, TIME) : 1.0;
	float att = ATTENUATION * cs;
	DIFFUSE_LIGHT += world_diffuse(NORMAL, LIGHT, LIGHT_COLOR, att);
	if (transmit > 0.0) {
		// Backlit foliage glows (sun behind the tree, low golden light).
		float back = pow(clamp(dot(VIEW, -LIGHT), 0.0, 1.0), 3.0);
		float thin = clamp(0.6 - dot(NORMAL, LIGHT) * 0.4, 0.0, 1.0);
		DIFFUSE_LIGHT += LIGHT_COLOR * back * thin * transmit * mix(0.3, 1.0, att) / PI;
	}
	SPECULAR_LIGHT += world_specular(NORMAL, LIGHT, VIEW, ALBEDO, ROUGHNESS, METALLIC, SPECULAR_AMOUNT, LIGHT_COLOR, att);
}
