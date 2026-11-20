'use client'
import { useLanguage } from '@/lib/i18n'

import {
  DEFAULT_PRINT_PARAMS,
  MATERIAL_PRESETS,
  type InfillPattern,
  type Material,
  type PrintParams,
} from '@/lib/print-params'

type Props = {
  open: boolean
  printParams: PrintParams
  onChange: (next: PrintParams) => void
  onClose: () => void
}

export function ParamsDrawer({ open, printParams, onChange, onClose }: Props) {
  const { t } = useLanguage()
  if (!open) return null

  const update = <K extends keyof PrintParams>(key: K, value: PrintParams[K]) => {
    const next = { ...printParams, [key]: value }
    if (key === 'material') {
      Object.assign(next, MATERIAL_PRESETS[value as Material])
    }
    onChange(next)
  }

  const field =
    'w-full px-3 py-2 rounded-lg border border-[#c5d0d8] bg-white/80 text-sm text-[#3d4a56] focus:outline-none focus:border-[#7a9ab0]'

  return (
    <div className="absolute inset-x-0 bottom-0 z-40 flex justify-center p-3 sm:p-6 pointer-events-none">
      <div
        role="dialog"
        aria-label={t("打印参数")}
        className="pointer-events-auto w-full max-w-xl max-h-[55vh] overflow-y-auto rounded-2xl border border-[#b8c6d0] bg-[rgba(245,248,250,0.96)] shadow-2xl p-5 animate-drawer-panel"
      >
        <div className="flex items-start justify-between gap-3 mb-4">
          <div>
            <h2 className="font-display text-xl text-[#3d4a56]">{t("打印参数")}</h2>
            <p className="text-sm text-[#7a8b9a] mt-1">{t("调整本次预测使用的打印参数")}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="min-h-[44px] px-4 rounded-lg bg-[#5c7a8c] text-white text-sm font-medium hover:bg-[#3d4a56] cursor-pointer"
          >{t("关闭")}{' '}</button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label className="text-sm text-[#3d4a56]">{t("Material")}{' '}<select
              className={`${field} mt-1`}
              value={printParams.material}
              onChange={(e) => update('material', e.target.value as Material)}
            >
              <option value="pla">PLA</option>
              <option value="abs">ABS</option>
            </select>
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Layer Height (mm)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              step="0.05"
              min="0.05"
              max="1"
              value={printParams.layer_height}
              onChange={(e) => update('layer_height', parseFloat(e.target.value))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Wall Thickness (mm)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="1"
              max="10"
              value={printParams.wall_thickness}
              onChange={(e) => update('wall_thickness', parseInt(e.target.value, 10))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Infill Density (%)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="0"
              max="100"
              value={printParams.infill_density}
              onChange={(e) => update('infill_density', parseInt(e.target.value, 10))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Infill Pattern")}{' '}<select
              className={`${field} mt-1`}
              value={printParams.infill_pattern}
              onChange={(e) => update('infill_pattern', e.target.value as InfillPattern)}
            >
              <option value="grid">{t("Grid")}</option>
              <option value="honeycomb">{t("Honeycomb")}</option>
            </select>
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Print Speed (mm/s)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="1"
              max="200"
              value={printParams.print_speed}
              onChange={(e) => update('print_speed', parseInt(e.target.value, 10))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Nozzle (°C)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="150"
              max="300"
              value={printParams.nozzle_temperature}
              onChange={(e) => update('nozzle_temperature', parseInt(e.target.value, 10))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Bed (°C)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="0"
              max="150"
              value={printParams.bed_temperature}
              onChange={(e) => update('bed_temperature', parseInt(e.target.value, 10))}
            />
          </label>
          <label className="text-sm text-[#3d4a56]">{t("Fan Speed (%)")}{' '}<input
              className={`${field} mt-1`}
              type="number"
              min="0"
              max="100"
              value={printParams.fan_speed}
              onChange={(e) => update('fan_speed', parseInt(e.target.value, 10))}
            />
          </label>
        </div>

        <button
          type="button"
          className="mt-4 text-xs text-[#7a8b9a] underline cursor-pointer"
          onClick={() => onChange({ ...DEFAULT_PRINT_PARAMS })}
        >{t("恢复默认参数")}{' '}</button>
      </div>
    </div>
  )
}
