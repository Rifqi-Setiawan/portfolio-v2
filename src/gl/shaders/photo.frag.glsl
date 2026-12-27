// Photo quad: depth-led crossfade (near first), recede blur, dim, and the about split
// (photo left of the line, cream right). Outputs linear colour.
uniform sampler2D tPhoto;   // sRGB texture → sampled linear; DataTexture rows are top-down
uniform sampler2D tDepth;
uniform sampler2D tCloseUp;  // the part of this picture that the camera lands on, in full sharpness
uniform vec3 uCloseUp;       // its centre in top-down image UV, followed by the fraction it covers
uniform float uCloseUpAmount;
uniform float uPhoto;
uniform float uRecede;
uniform float uFlightShade;
uniform float uRecedeBlur;
uniform float uBlur;        // photo.blur
uniform float uDim;
uniform float uSplit;
uniform float uDepthSoft;
uniform float uDepthGrow;
uniform float uTime;
uniform vec2 uRes;
uniform vec2 uOverscan;
uniform vec3 uCream;        // linear
uniform sampler2D tEyePrint; // the retained Contacts print, in display colour
uniform vec4 uEyeCrop;       // centre, then width/height in photo UV
uniform float uEyePrint;

uniform sampler2D tPlate;    // the room without the person
uniform sampler2D tLayers;   // cut-out (top); depth of the person and of the empty room (bottom left, right)
uniform sampler2D tFront;    // out-of-focus foreground with alpha, drawn wider than the picture
uniform vec2 uShift;         // picture UV per unit of depth
uniform vec2 uDepthRange;
uniform vec2 uFrontPlace;    // depth, and how much wider the foreground picture is
uniform float uRoom;
uniform float uFront;

varying vec2 vUv;

#include <split_mask>
#include <brush_mask>

// The sheet is 1600x1352: a 1600x900 cut-out above two 800x450 depth tiles that start at row 902.
float cutout(vec2 p) {
  return texture2D(tLayers, clamp(p, vec2(.0005), vec2(.9995)) * vec2(1.0, 900.0 / 1352.0)).r;
}
float depthAt(vec2 p, float tile) {
  p = clamp(p, vec2(.002, .003), vec2(.998, .997));
  float d = texture2D(tLayers, vec2((p.x + tile) * .5, (902.0 + 450.0 * p.y) / 1352.0)).r;
  return mix(uDepthRange.x, uDepthRange.y, d);
}
/** The photograph, with the sharper close-up laid over the area it shows. Its soft outline closes on landing. */
vec3 picture(vec2 p, vec2 dx, vec2 dy) {
  vec3 col = textureGrad(tPhoto, p, dx, dy).rgb;
  if (uCloseUpAmount <= 0.0) return col;
  vec2 q = (p - uCloseUp.xy) / uCloseUp.z + .5;
  vec2 inside = min(q, 1.0 - q);
  float cover = smoothstep(0.0, max(.12 * (1.0 - uCloseUpAmount), .001), min(inside.x, inside.y));
  return mix(col, textureGrad(tCloseUp, q, dx / uCloseUp.z, dy / uCloseUp.z).rgb, cover * smoothstep(0.0, .5, uCloseUpAmount));
}
/** The finished picture seen from beside its own viewpoint: the person and the room each move by their distance. */
vec3 layered(vec2 uv) {
  vec2 dx = dFdx(uv), dy = dFdy(uv);
  vec2 person = uv, back = uv;
  for (int i = 0; i < 3; i++) {
    person = uv + uShift * depthAt(person, 0.0);
    back = uv + uShift * depthAt(back, 1.0);
  }
  float cover = cutout(person);
  // Behind the outline the finished picture holds the person, so the empty room fills in there.
  vec3 behind = mix(picture(back, dx, dy), textureGrad(tPlate, back, dx, dy).rgb, smoothstep(0.0, .03, cutout(back)));
  if (cover <= .004) return behind;
  // Take the old background out of half-covered pixels before laying them over the new one.
  vec3 own = max(picture(person, dx, dy) - (1.0 - cover) * textureGrad(tPlate, person, dx, dy).rgb, 0.0);
  return own + (1.0 - cover) * behind;
}

void main() {
  vec2 screenUv = gl_FragCoord.xy / uRes;
  float right = splitRight(screenUv);
  if (right == 1.0 && uEyePrint == 0.0) {
    gl_FragColor = vec4(uCream * (1.0 - uDim), 1.0);
    #include <colorspace_fragment>
    return;
  }
  // Preserve the central subject's projected size as the camera recedes.
  // Compress UVs smoothly towards the perimeter of the extended plane. With
  // a complete source crop (overscan = 1), this is the original photograph.
  vec2 centered = vec2(vUv.x, 1.0 - vUv.y) * 2.0 - 1.0;
  vec2 uv = .5 + .5 * centered * uOverscan / (1.0 + (uOverscan - 1.0) * centered * centered);
  uv = mix(uv, clamp(.5 + .5 * centered * uOverscan, 0.0, 1.0), uSplit);
  float blur = uBlur + uRecede * uRecedeBlur;
  vec3 col;
  if (blur > 0.001) {
    // A round defocus disc in screen pixels, independent of crop, aspect and DPR.
    float radius = .0135 * uRes.y * blur;
    vec2 dx = dFdx(uv) * radius;
    vec2 dy = dFdy(uv) * radius;
    // A centre and three opposing pairs retain a round disc. Mips integrate
    // each tap's footprint; only the defocused room uses this branch.
    float bias = max(blur * 2.0, log2(1.0 + .35 * radius));
    col = texture2D(tPhoto, uv, bias).rgb;
    vec2 a = .76 * dx, b = .38 * dx + .658 * dy, c = .38 * dx - .658 * dy;
    col += texture2D(tPhoto, uv + a, bias).rgb + texture2D(tPhoto, uv - a, bias).rgb;
    col += texture2D(tPhoto, uv + b, bias).rgb + texture2D(tPhoto, uv - b, bias).rgb;
    col += texture2D(tPhoto, uv + c, bias).rgb + texture2D(tPhoto, uv - c, bias).rgb;
    col /= 7.0;
    if (uRoom > 0.0) col = mix(layered(uv), col, smoothstep(0.0, .3, uRecede));
  } else {
    col = uRoom > 0.0 ? layered(uv) : picture(uv, dFdx(uv), dFdy(uv));
  }
  if (uFront > 0.0) {
    vec4 front = texture2D(tFront, .5 + (uv - .5 + uShift * uFrontPlace.x) / uFrontPlace.y);
    col = mix(col, front.rgb, front.a * uFront);
  }

  // Depth-led reveal: near areas first, the far wall last (depthSoft = spread of the front).
  float a = uPhoto;
  if (uPhoto > 0.0 && uPhoto < 1.0) {
    float d = pow(texture2D(tDepth, uv).r, 1.0 / max(uDepthGrow, 1e-3));
    float soft = max(uDepthSoft, 1e-3);
    a = smoothstep(0.0, 1.0, clamp((uPhoto * (1.0 + soft) - (1.0 - d) * soft), 0.0, 1.0));
  }

  vec2 edgeDistance = abs(screenUv * 2.0 - 1.0);
  col *= 1.0 - uFlightShade * .60 * smoothstep(.52, 1.0, max(edgeDistance.x, edgeDistance.y));
  // The settled About stroke extends the ink-on-cream treatment across its photo.
  vec3 trailGround = mix(vec3(.015, .016, .017), uCream, uSplit);
  col = mix(col, trailGround, brushMask(screenUv));
  col = mix(col, uCream, right);
  if (uEyePrint > 0.0) {
    vec2 eyeUv = .5 + (uv - uEyeCrop.xy) / uEyeCrop.zw;
    if (all(greaterThanEqual(eyeUv, vec2(0.0))) && all(lessThanEqual(eyeUv, vec2(1.0)))) {
      // Start with the same ink composited onto the same paper as the DOM canvas.
      vec4 mark = texture2D(tEyePrint, eyeUv);
      vec3 paper = sRGBTransferOETF(vec4(uCream, 1.0)).rgb;
      vec3 printed = sRGBTransferEOTF(vec4(mix(paper, mark.rgb, mark.a), 1.0)).rgb;
      col = mix(col, printed, uEyePrint);
    }
  }
  a = mix(a, 1.0, right);
  col *= 1.0 - uDim;
  if (a < 0.002) discard;
  gl_FragColor = vec4(col, a);
  #include <colorspace_fragment>
}
