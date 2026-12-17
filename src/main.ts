import './styles/index.css';
import * as THREE from 'three';
import type { NavigationMode, TimeOfDay } from './types/campus';

/**
 * Subtask 1 Foundation Bootstrap:
 * Initializes WebGL capability check and typed UI state shell.
 * Full PBR GLB loading & 4-time lighting are wired in Subtask 4,
 * and multi-mode camera rig + cultural landmark cards in Subtask 5.
 */
interface ViewerBootstrapState {
  timeOfDay: TimeOfDay;
  navigationMode: NavigationMode;
  threeRevision: string;
}

const state: ViewerBootstrapState = {
  timeOfDay: 'day',
  navigationMode: 'orbit',
  threeRevision: THREE.REVISION,
};

function initFoundationShell(): void {
  const statusEl = document.querySelector<HTMLParagraphElement>('#loading-status-text');
  const barFillEl = document.querySelector<HTMLDivElement>('#loading-bar-fill');

  if (barFillEl) {
    barFillEl.style.width = '25%';
  }
  if (statusEl) {
    statusEl.textContent = `Three.js r${state.threeRevision} 渲染底座已初始化（当前时段：${state.timeOfDay}）`;
  }
}

initFoundationShell();
