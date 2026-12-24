shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;

// Full-screen pass drawn first among transparents (render_priority -128):
//  * ink outlines from depth discontinuities (cartoon silhouettes)
//  * depth-of-field that only softens the far background (miniature look),
//    in-focus band follows the player's distance, so nothing near the scooter
//    or in front of it gets smeared
//  * colour grade: saturation, split-toning, soft vignette
uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;

uniform float focus_dist = 30.0;      // camera -> player distance (set from script)
uniform float dof_enabled = 1.0;
uniform float dof_start = 14.0;        // metres behind the focus plane where blur starts
uniform float dof_range = 45.0;       // metres until full blur
uniform float near_start = 9.0;       // metres in front of the focus plane
uniform float near_range = 9.0;
uniform float blur_px = 6.0;          // max radius at 1080p
uniform float outline_enabled = 1.0;
uniform float outline_px = 1.3;       // at 1080p
uniform vec3 ink : source_color = vec3(0.17, 0.11, 0.16);
uniform float vignette = 0.16;
uniform vec3 shadow_tint : source_color = vec3(0.97, 0.93, 1.03);   // soft warm lilac
uniform vec3 high_tint : source_color = vec3(1.08, 1.01, 0.88);     // golden-hour honey
uniform float night = 0.0;

void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
}

float lin_depth(vec2 uv, mat4 inv_proj) {
	float d = texture(depth_tex, uv).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(uv, d) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(uv * 2.0 - 1.0, d);
#endif
	vec4 v = inv_proj * vec4(ndc, 1.0);
	return -v.z / v.w;
}

float ign(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

float coc_of(float z) {
	float far = smoothstep(focus_dist + dof_start, focus_dist + dof_start + dof_range, z);
	float near = 1.0 - smoothstep(focus_dist - near_start - near_range, focus_dist - near_start, z);
	return max(far, near);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 px = 1.0 / VIEWPORT_SIZE;
	float res_k = VIEWPORT_SIZE.y / 1080.0;
	vec3 col = texture(screen_tex, uv).rgb;
	float z = lin_depth(uv, INV_PROJECTION_MATRIX);

	// --- miniature depth of field: near + far, scatter-as-gather ---
	// A sample contributes when its own blur disc reaches this pixel. Samples
	// behind us only count as far as our own blur allows, so blurry
	// foreground spills softly over sharp things but never the reverse.
	if (dof_enabled > 0.5) {
		float R = blur_px * res_k;
		float coc_c = coc_of(z);
		float probe = coc_c;
		for (int k = 0; k < 4; k++) {
			vec2 o = vec2(cos(float(k) * 1.5708 + 0.4), sin(float(k) * 1.5708 + 0.4)) * R * 0.8;
			probe = max(probe, coc_of(lin_depth(uv + o * px, INV_PROJECTION_MATRIX)));
		}
		if (probe > 0.02) {
			float rot = ign(FRAGCOORD.xy) * 6.2831;
			vec3 acc = col;
			float wsum = 1.0;
			for (int i = 0; i < 20; i++) {
				float fi = float(i) + 0.5;
				float a = fi * 2.39996 + rot;
				float dist = sqrt(fi / 20.0) * R;
				vec2 o = vec2(cos(a), sin(a)) * dist;
				vec2 suv = uv + o * px;
				float sz = lin_depth(suv, INV_PROJECTION_MATRIX);
				float coc_s = coc_of(sz);
				float reach = (sz < z - 0.5) ? coc_s : min(coc_s, coc_c);
				float w = smoothstep(dist - 1.5, dist + 0.5, reach * R);
				acc += texture(screen_tex, suv).rgb * w;
				wsum += w;
			}
			col = acc / wsum;
		}
	}

	// --- ink outlines on depth discontinuities ---
	if (outline_enabled > 0.5) {
		float o = outline_px * res_k;
		float zl = lin_depth(uv + vec2(-o, 0.0) * px, INV_PROJECTION_MATRIX);
		float zr = lin_depth(uv + vec2(o, 0.0) * px, INV_PROJECTION_MATRIX);
		float zu = lin_depth(uv + vec2(0.0, -o) * px, INV_PROJECTION_MATRIX);
		float zd = lin_depth(uv + vec2(0.0, o) * px, INV_PROJECTION_MATRIX);
		// Laplacian: flat/sloped planes give ~0, silhouettes give a spike.
		// Only the nearer side of an edge gets ink (zn < z).
		float lap = (zl + zr + zu + zd) - 4.0 * z;
		float zn = min(min(zl, zr), min(zu, zd));
		float rel = lap / max(z, 1.0);
		float edge = smoothstep(0.035, 0.09, rel);
		edge *= 1.0 - smoothstep(90.0, 170.0, z);     // fade far away
		edge *= step(z, 300.0);                       // not on the sky
		// Soft coloured line: a darker, slightly purple version of the
		// surface colour (no black ink) → light cel look.
		vec3 ink_col = col * vec3(0.62, 0.56, 0.68);
		col = mix(col, ink_col, edge * 0.7);
	}

	// --- grade (saturation/contrast live in the Environment so they work
	// the same on every renderer; here only multiplicative tints) ---
	float l = dot(col, vec3(0.299, 0.587, 0.114));
	col *= mix(shadow_tint, high_tint, smoothstep(0.15, 0.75, l));
	vec2 v = uv - 0.5;
	col *= 1.0 - vignette * smoothstep(0.4, 0.95, length(v * vec2(1.0, 0.85)));
	ALBEDO = max(col, vec3(0.0));
}
