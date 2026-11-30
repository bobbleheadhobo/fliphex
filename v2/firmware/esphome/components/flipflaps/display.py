import esphome.codegen as cg
import esphome.config_validation as cv
from esphome import pins
from esphome.components import display
from esphome.const import CONF_ID, CONF_LAMBDA, CONF_UPDATE_INTERVAL

DEPENDENCIES = []
flipflaps_ns = cg.esphome_ns.namespace("flipflaps_wall")
FlipFlapsDisplay = flipflaps_ns.class_("FlipFlapsDisplay", display.DisplayBuffer)

CONF_DATA_PIN = "data_pin"
CONF_CLOCK_PIN = "clock_pin"
CONF_LATCH_PIN = "latch_pin"
CONF_POLARITY_PIN = "polarity_pin"
CONF_PULSE_PIN = "pulse_pin"
CONF_MODULE_ROWS = "module_rows"
CONF_MODULE_COLS = "module_cols"
CONF_MODULES = "modules"
CONF_X = "x"
CONF_Y = "y"
CONF_ROTATED = "rotated"
CONF_PULSE_MS = "pulse_ms"
CONF_MAX_PARALLEL = "max_parallel"
CONF_MAX_PER_MODULE = "max_per_module"
CONF_SUPPLY_VOLTS = "supply_volts"
CONF_COIL_OHMS = "coil_ohms"
CONF_SUPPLY_AMPS = "supply_amps"
CONF_SCENE = "scene"
CONF_INVERT = "invert"

MODULE_SCHEMA = cv.Schema({
    cv.Required(CONF_X): cv.int_range(min=0, max=1023),
    cv.Required(CONF_Y): cv.int_range(min=0, max=1023),
    cv.Optional(CONF_ROTATED, default=False): cv.boolean,
})

CONFIG_SCHEMA = display.FULL_DISPLAY_SCHEMA.extend({
    cv.GenerateID(): cv.declare_id(FlipFlapsDisplay),
    cv.Required(CONF_DATA_PIN): pins.internal_gpio_output_pin_schema,
    cv.Required(CONF_CLOCK_PIN): pins.internal_gpio_output_pin_schema,
    cv.Required(CONF_LATCH_PIN): pins.internal_gpio_output_pin_schema,
    cv.Required(CONF_POLARITY_PIN): pins.internal_gpio_output_pin_schema,
    cv.Required(CONF_PULSE_PIN): pins.internal_gpio_output_pin_schema,
    cv.Optional(CONF_MODULE_ROWS, default=16): cv.int_range(min=1, max=64),
    cv.Optional(CONF_MODULE_COLS, default=16): cv.int_range(min=1, max=64),
    # modules in SHIFT-CHAIN order (first = the one wired to the ESP32)
    cv.Required(CONF_MODULES): cv.All(cv.ensure_list(MODULE_SCHEMA), cv.Length(min=1)),
    cv.Optional(CONF_PULSE_MS, default=16.0): cv.float_range(min=1.0, max=60.0),
    cv.Optional(CONF_MAX_PARALLEL, default=8): cv.int_range(min=1, max=64),
    cv.Optional(CONF_MAX_PER_MODULE, default=4): cv.int_range(min=1, max=16),
    cv.Optional(CONF_SUPPLY_VOLTS, default=5.0): cv.float_range(min=3.0, max=24.0),
    cv.Optional(CONF_COIL_OHMS, default=5.5): cv.float_range(min=0.5, max=100.0),
    # the 5 V supply's rated current: the coils in one pulse stay under 85 % of it
    cv.Optional(CONF_SUPPLY_AMPS, default=3.0): cv.float_range(min=0.5, max=100.0),
    cv.Optional(CONF_SCENE, default="clock"): cv.string,
    cv.Optional(CONF_INVERT, default=False): cv.boolean,
}).extend(cv.polling_component_schema("1s"))


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await display.register_display(var, config)
    for key, setter in ((CONF_DATA_PIN, "set_data_pin"), (CONF_CLOCK_PIN, "set_clock_pin"),
                        (CONF_LATCH_PIN, "set_latch_pin"), (CONF_POLARITY_PIN, "set_polarity_pin"),
                        (CONF_PULSE_PIN, "set_pulse_pin")):
        pin = await cg.gpio_pin_expression(config[key])
        cg.add(getattr(var, setter)(pin))
    cg.add(var.set_module_size(config[CONF_MODULE_ROWS], config[CONF_MODULE_COLS]))
    for m in config[CONF_MODULES]:
        cg.add(var.add_module(m[CONF_X], m[CONF_Y], m[CONF_ROTATED]))
    cg.add(var.set_pulse_ms(config[CONF_PULSE_MS]))
    cg.add(var.set_max_parallel(config[CONF_MAX_PARALLEL]))
    cg.add(var.set_max_per_module(config[CONF_MAX_PER_MODULE]))
    cg.add(var.set_supply(config[CONF_SUPPLY_VOLTS], config[CONF_COIL_OHMS]))
    cg.add(var.set_supply_amps(config[CONF_SUPPLY_AMPS]))
    cg.add(var.set_start_scene(config[CONF_SCENE]))
    cg.add(var.set_invert(config[CONF_INVERT]))
    if CONF_LAMBDA in config:
        lambda_ = await cg.process_lambda(config[CONF_LAMBDA], [(display.DisplayRef, "it")], return_type=cg.void)
        cg.add(var.set_writer(lambda_))
