shader_type sky;

#include "res://shaders/common.gdshaderinc"

// Stylized sky: zenith/horizon gradient, sun disc with a warm halo, soft
// cumulus clouds lit from the sun side, stars at night. Also feeds ambient
// light and reflections (radiance), so it is kept cheap there.
uniform vec3 zenith_color : source_color = vec3(0.42, 0.66, 0.88);
uniform vec3 horizon_color : source_color = vec3(0.95, 0.88, 0.80);
uniform vec3 ground_color : source_color = vec3(0.62, 0.58, 0.55);
uniform vec3 sun_color : source_color = vec3(1.0, 0.85, 0.65);
uniform vec3 cloud_light : source_color = vec3(1.0, 0.96, 0.92);
uniform vec3 cloud_shade : source_color = vec3(0.72, 0.70, 0.80);
uniform float cloud_cover = 0.48;
uniform float cloud_time = 0.0;
uniform float sun_size = 0.035;
uniform float night = 0.0;

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += vnoise(p) * a;
		p = p * 2.03 + vec2(1.7, 9.2);
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	vec3 col = mix(horizon_color, zenith_color, pow(clamp(h, 0.0, 1.0), 0.55));
	// warm band just above the horizon toward the sun
	vec3 sdir = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0.0, 1.0, 0.0);
	float sd = dot(d, sdir);
	float toward = pow(clamp(sd * 0.5 + 0.5, 0.0, 1.0), 3.0);
	col = mix(col, sun_color * 1.05, toward * (1.0 - smoothstep(0.0, 0.35, h)) * 0.55 * (1.0 - night));
	col = mix(col, ground_color, smoothstep(0.0, -0.12, h));

	// sun disc + halo (HDR so it blooms)
	float day = 1.0 - night;
	if (LIGHT0_ENABLED) {
		float disc = smoothstep(cos(sun_size * 1.25), cos(sun_size), sd);
		float halo = pow(max(sd, 0.0), 10.0) * 0.35 + pow(max(sd, 0.0), 120.0) * 0.8;
		col += sun_color * halo * day;
		col = mix(col, sun_color * 7.0, disc * day * step(0.0, h));
		// moon at night (the light becomes the moon)
		col = mix(col, vec3(1.0, 0.98, 0.9) * 2.5, disc * night * step(0.0, h));
	}

	// clouds on a curved dome
	if (h > 0.0) {
		vec2 uv = d.xz / (h + 0.12) * 1.4 + vec2(cloud_time * 0.02, cloud_time * 0.008);
		float n = AT_CUBEMAP_PASS ? vnoise(uv) * 0.6 + vnoise(uv * 2.1) * 0.4 : fbm(uv);
		float cov = smoothstep(1.0 - cloud_cover, 1.0 - cloud_cover + 0.28, n);
		// light from the sun side: sample toward the sun, thinner = brighter
		vec2 toward_sun = normalize(sdir.xz + 1e-4) * 0.08;
		float n2 = AT_CUBEMAP_PASS ? n : fbm(uv + toward_sun);
		float lit = clamp(0.55 + (n - n2) * 4.0, 0.0, 1.0);
		vec3 ccol = mix(cloud_shade, cloud_light, lit);
		ccol += sun_color * pow(max(sd, 0.0), 6.0) * 0.6 * day;   // silver lining
		ccol = mix(ccol, ccol * vec3(0.25, 0.27, 0.4), night * 0.85);
		float fade = smoothstep(0.0, 0.18, h);
		col = mix(col, ccol, cov * fade * 0.92);
		// stars between the clouds
		if (night > 0.01 && !AT_CUBEMAP_PASS) {
			vec3 sp = d * 160.0;
			float st = step(0.9965, hash13(floor(sp)));
			float tw = 0.6 + 0.4 * sin(TIME * 2.0 + hash13(floor(sp) + 3.0) * 20.0);
			col += vec3(0.9, 0.92, 1.0) * st * tw * night * (1.0 - cov) * smoothstep(0.05, 0.3, h) * 1.5;
		}
	}
	COLOR = col;
}
