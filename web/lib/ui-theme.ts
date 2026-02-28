export type UiSkin = "ios_widget_neo";

export interface SurfaceToken {
  radiusLg: number;
  radiusMd: number;
  blur: number;
  stroke: string;
  fill: string;
  shadow: string;
}

export interface FrameRecipe {
  id: "none" | "kodak_film" | "polaroid" | "oil_paint";
  outerRatio: number;
  innerRatio: number;
  borderTop: number;
  borderBottom: number;
  borderSide: number;
  textureStrength: number;
}

export interface MotionPreset {
  enterMs: number;
  dropMs: number;
  ceremonyMs: number;
}

export const UI_SKIN: UiSkin = "ios_widget_neo";

export const SURFACE_TOKEN: SurfaceToken = {
  radiusLg: 24,
  radiusMd: 16,
  blur: 20,
  stroke: "rgba(255,255,255,0.42)",
  fill: "rgba(255,255,255,0.58)",
  shadow: "0 20px 50px rgba(18,24,38,0.18)",
};

export const MOTION_PRESET: MotionPreset = {
  enterMs: 120,
  dropMs: 220,
  ceremonyMs: 1200,
};

export const FRAME_RECIPES: Record<FrameRecipe["id"], FrameRecipe> = {
  none: {
    id: "none",
    outerRatio: 1,
    innerRatio: 1,
    borderTop: 0,
    borderBottom: 0,
    borderSide: 0,
    textureStrength: 0.04,
  },
  kodak_film: {
    id: "kodak_film",
    outerRatio: 1.02,
    innerRatio: 1,
    borderTop: 0.034,
    borderBottom: 0.052,
    borderSide: 0.038,
    textureStrength: 0.16,
  },
  polaroid: {
    id: "polaroid",
    outerRatio: 0.92,
    innerRatio: 1,
    borderTop: 0.055,
    borderBottom: 0.21,
    borderSide: 0.065,
    textureStrength: 0.2,
  },
  oil_paint: {
    id: "oil_paint",
    outerRatio: 0.92,
    innerRatio: 1,
    borderTop: 0.085,
    borderBottom: 0.11,
    borderSide: 0.09,
    textureStrength: 0.28,
  },
};
