export type TimeOfDay = 'dawn' | 'day' | 'dusk' | 'night';

export type NavigationMode = 'orbit' | 'walk';

export interface CameraPreset {
  id: string;
  label: string;
  position: [number, number, number];
  target: [number, number, number];
  isInterior?: boolean;
}

export interface LandmarkInfo {
  nodeName: string;
  title: string;
  zone: string;
  summary: string;
  highlights: string[];
  presetId: string;
}
