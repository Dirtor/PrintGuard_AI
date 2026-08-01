; generated test gcode for PrintGuard batch tests
; nozzle_temperature = 210
; bed_temperature = 60
; layer_height = 0.2
; print_speed = 50
; infill_density = 20
; infill_pattern = grid
; wall_thickness = 2
; fan_speed = 100
; filament_type = PLA
G28
G1 F3000 X10 Y10 Z0.2
M104 S210
M140 S60
M109 S210
M190 S60
G1 X20 Y20 E1 F1800
M104 S0
M140 S0
