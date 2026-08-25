/** Map API failure-type labels (English) to user-facing Chinese. */
export const FAILURE_TYPE_ZH: Record<string, string> = {
  'Poor First Layer Adhesion': '首层粘附不良',
  "Elephant's Foot": '象脚',
  'Spaghetti / Detached Print': '炒面 / 模型脱落',
  'First Layer Failure': '首层失败',
  'Warping': '翘边',
  'Curling Corners': '边角卷曲',
  'Layer Separation (Delamination)': '分层',
  'Skipped Layers': '缺层',
  'Under-Extrusion': '挤出不足',
  'Over-Extrusion': '挤出过量',
  'Inconsistent Extrusion': '挤出不稳定',
  'Layer Shift': '层错位',
  'Ringing / Ghosting': '振纹 / 鬼影',
  'Dimensional Inaccuracy': '尺寸偏差',
  'Stringing / Oozing': '拉丝 / 渗料',
  'Blobs / Zits': '疙瘩 / 斑点',
  'Pillowing (Top Surface)': '顶面起皮',
  'Poor Top Surface': '顶面质量差',
  'Poor Bridging': '桥接不良',
  'Support Failure': '支撑失效',
  'Support Collapse': '支撑塌陷',
  'Overhang Sagging': '悬垂下垂',
  'Nozzle Clog': '喷嘴堵塞',
  'Filament Grinding': '耗材磨料',
}

export function failureTypeLabel(label: string): string {
  return FAILURE_TYPE_ZH[label] ?? label
}
