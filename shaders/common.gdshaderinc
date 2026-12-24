// Shared helpers for the stylized look.
global uniform float night_factor;
global uniform float dusk;
global uniform float wetness;
global uniform float wind;
global uniform vec3 player_pos;
global uniform vec3 cam_pos;
global uniform float see_through_on;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float hash13(vec3 p3) {
	p3 = fract(p3 * 0.1031);
	p3 += dot(p3, p3.zyx + 31.32);
	return fract((p3.x + p3.y) * p3.z);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), u.x),
			mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), u.x), u.y);
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int idx = x + y * 4;
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0,
			3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[idx] + 0.5) / 16.0;
}

// Round see-through "window" around the player: geometry that is nearer to
// the camera than the scooter and inside a screen-space circle around it is
// cut away with a crisp edge. Returns 0 = keep, 1 = cut, and sets `rim` to
// 1 on a thin band at the edge of the hole (drawn as a highlight).
float cutout(vec3 wpos, vec3 vpos, mat4 view, mat4 proj, out float rim) {
	rim = 0.0;
	if (see_through_on < 0.5 || wpos.y < 0.6) {
		return 0.0;
	}
	vec3 target = player_pos + vec3(0.0, 0.8, 0.0);
	float d_frag = length(wpos - cam_pos);
	float d_player = length(target - cam_pos);
	if (d_frag > d_player - 1.2) {
		return 0.0;
	}
	// Compare directions in view space (renderer independent): x/z, y/z.
	vec3 pv = (view * vec4(target, 1.0)).xyz;
	vec2 a = vpos.xy / max(-vpos.z, 0.01);
	vec2 b = pv.xy / max(-pv.z, 0.01);
	float r = length(a - b);
	float radius = 4.6 / max(-pv.z, 1.0);   // ~4.6 m around the scooter
	rim = 1.0 - smoothstep(0.0, radius * 0.07, abs(r - radius));
	return 1.0 - step(radius, r);
}

// Drifting cloud shadows (0.7 .. 1.0).
float cloud_shadow(vec3 wpos, float time) {
	vec2 p = wpos.xz * 0.018 + vec2(time * 0.012, time * 0.006);
	float n = vnoise(p) * 0.65 + vnoise(p * 2.3 + 7.1) * 0.35;
	return mix(1.0, 0.9, smoothstep(0.5, 0.7, n));
}

// "Clay" diffuse used everywhere: smooth wrapped lambert (soft terminator
// like the GoGo-Town look), shadows softened. Name kept for call sites.
// Light cel shading: two soft bands (lit / shade) with a gentle wrap so
// forms still read; shadows are softened to a band too. Shade side stays
// bright (ambient does the rest) → low contrast, cartoon pop.
vec3 toon_diffuse(vec3 n, vec3 l, vec3 light_color, float atten) {
	float ndl = dot(n, l);
	float band = smoothstep(-0.02, 0.12, ndl);
	float wrap = clamp((ndl + 0.5) / 1.5, 0.0, 1.0);
	float lit = mix(0.42, 1.0, band) * mix(0.9, 1.0, wrap);
	float sh = mix(0.42, 1.0, smoothstep(0.3, 0.7, atten));
	return light_color * min(lit, sh) / PI * 1.0;
}

// Soft wrapped lambert: the friendly "toy" falloff.
vec3 soft_diffuse(vec3 n, vec3 l, vec3 light_color, float atten) {
	float ndl = dot(n, l);
	float w = clamp((ndl + 0.45) / 1.45, 0.0, 1.0);
	w = smoothstep(0.0, 1.0, w);
	return light_color * w * atten / PI;
}

// --- "stylized PBR" lighting used by the world shaders ----------------------
// Diffuse: lambert with a gentle wrap so forms stay soft and readable; real
// shadows (sky ambient + SSAO/SSIL fill them in).
vec3 world_diffuse(vec3 n, vec3 l, vec3 light_color, float atten) {
	float ndl = dot(n, l);
	float w = clamp((ndl + 0.25) / 1.25, 0.0, 1.0);
	w = w * w * (3.0 - 2.0 * w) * 0.55 + clamp(ndl, 0.0, 1.0) * 0.45;
	// shadow terminator stays a touch warm, never pitch black
	float sh = smoothstep(0.05, 0.95, atten);
	return light_color * w * mix(0.08, 1.0, sh) / PI;
}

// GGX / Smith / Schlick, the same model the engine uses, so direct sun
// highlights match the reflections from the sky and SSR.
vec3 world_specular(vec3 n, vec3 l, vec3 v, vec3 albedo, float roughness, float metallic,
		float spec_amount, vec3 light_color, float atten) {
	float ndl = clamp(dot(n, l), 0.0, 1.0);
	if (ndl <= 0.0 || spec_amount <= 0.001 && metallic <= 0.001) {
		return vec3(0.0);
	}
	vec3 h = normalize(l + v);
	float ndh = clamp(dot(n, h), 0.0, 1.0);
	float ndv = clamp(dot(n, v), 1e-3, 1.0);
	float ldh = clamp(dot(l, h), 0.0, 1.0);
	float r = max(roughness, 0.04);
	float a = r * r;
	float a2 = a * a;
	float dd = ndh * ndh * (a2 - 1.0) + 1.0;
	float D = a2 / (PI * dd * dd);
	float k = a * 0.5;
	float vis = 0.25 / ((ndl * (1.0 - k) + k) * (ndv * (1.0 - k) + k));
	vec3 f0 = mix(vec3(0.16 * spec_amount * spec_amount), albedo, metallic);
	vec3 F = f0 + (1.0 - f0) * pow(1.0 - ldh, 5.0);
	return D * vis * F * ndl * light_color * smoothstep(0.05, 0.95, atten);
}
