export type FileType = 'stl' | 'gcode'

export interface PrintParams {
  layer_height: number
  wall_thickness: number
  infill_density: number
  infill_pattern: 'grid' | 'honeycomb'
  nozzle_temperature: number
  bed_temperature: number
  print_speed: number
  material: 'pla' | 'abs' | 'petg'
  fan_speed: number
}

export interface CreatePredictPayloadInput {
  filePath: string
  fileName: string
  fileType: FileType
  useEmbeddedSettings: boolean
  printParams: PrintParams
}

export interface PredictPayload {
  file_path: string
  file_name: string
  print_params?: PrintParams
}

export function createPredictPayload({
  filePath,
  fileName,
  fileType,
  useEmbeddedSettings,
  printParams,
}: CreatePredictPayloadInput): PredictPayload {
  const payload: PredictPayload = {
    file_path: filePath,
    file_name: fileName,
  }

  if (fileType !== 'gcode' || !useEmbeddedSettings) {
    payload.print_params = printParams
  }

  return payload
}
