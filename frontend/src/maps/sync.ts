import type { Map as MlMap } from 'maplibre-gl';

/**
 * Links the cameras of several maps. A re-entrancy lock prevents feedback loops: jumpTo() on a
 * follower fires its own 'move' event synchronously, which is ignored while the lock is held.
 */
export class CameraSync {
  private maps = new Set<MlMap>();
  private lock = false;
  linked = true;

  register(map: MlMap): () => void {
    const handler = () => {
      if (this.lock || !this.linked) return;
      this.lock = true;
      try {
        const cam = { center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch() };
        for (const other of this.maps) if (other !== map) other.jumpTo(cam);
      } finally {
        this.lock = false;
      }
    };
    map.on('move', handler);
    // A newly added map adopts the camera of an existing one.
    const leader = this.maps.values().next().value as MlMap | undefined;
    if (leader && this.linked) map.jumpTo({ center: leader.getCenter(), zoom: leader.getZoom() });
    this.maps.add(map);
    return () => {
      map.off('move', handler);
      this.maps.delete(map);
    };
  }

  /** Re-align all maps to the given one (used when re-linking). */
  alignTo(map: MlMap) {
    this.lock = true;
    try {
      for (const other of this.maps) if (other !== map) other.jumpTo({ center: map.getCenter(), zoom: map.getZoom() });
    } finally {
      this.lock = false;
    }
  }

  first(): MlMap | undefined {
    return this.maps.values().next().value as MlMap | undefined;
  }
}

export const cameraSync = new CameraSync();
