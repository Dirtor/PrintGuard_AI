import { createPredictPayload, type PrintParams } from './preflight'

const printParams: PrintParams = {
  layer_height: 0.2,
  wall_thickness: 2,
  infill_density: 20,
  infill_pattern: 'grid',
  nozzle_temperature: 210,
  bed_temperature: 60,
  print_speed: 50,
  material: 'pla',
  fan_speed: 100,
}

describe('createPredictPayload', () => {
  it('omits print parameters when G-code embedded settings are enabled', () => {
    expect(
      createPredictPayload({
        filePath: 'storage/uploads/part.gcode',
        fileName: 'part.gcode',
        fileType: 'gcode',
        useEmbeddedSettings: true,
        printParams,
      }),
    ).toEqual({
      file_path: 'storage/uploads/part.gcode',
      file_name: 'part.gcode',
    })
  })

  it.each([
    ['STL', 'stl', true],
    ['G-code override mode', 'gcode', false],
  ] as const)('includes all print parameters for %s', (_label, fileType, useEmbeddedSettings) => {
    expect(
      createPredictPayload({
        filePath: `storage/uploads/part.${fileType}`,
        fileName: `part.${fileType}`,
        fileType,
        useEmbeddedSettings,
        printParams,
      }),
    ).toMatchObject({ print_params: printParams })
  })
})
