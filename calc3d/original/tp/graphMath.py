# graphMath.py
# 3D Graphing Calculator (15-112 TP3): settings, math and geometry.
#   - constants for the layout, colors and settings
#   - zoom, rotation and projection of points onto the screen
#   - reading expressions (tokenize) and working them out (evaluate)
#   - sampling graphs (marching squares and cubes) and clipping
#   - the calculus the tools use (slopes, Simpson's rule, Newton's method)
# This is the bottom file: it uses none of the others.

from cmu_graphics import *
import math

#############################################################
# Layout constants (set once, reused by drawing and clicks)
#############################################################

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700
GRAPH_WIDTH = 700                          # left panel: x in [0, 700)
PANEL_LEFT = GRAPH_WIDTH                   # right panel: x in [700, 1200)
PANEL_WIDTH = WINDOW_WIDTH - GRAPH_WIDTH   # 500
MARGIN = 20                                # outer padding inside each panel
# Graph panel: top button row
RESET_LEFT = MARGIN
RESET_TOP = MARGIN
RESET_WIDTH = 90
RESET_HEIGHT = 32
BUTTON_CORNER = 8           # corner radius shared by all boxed buttons
# 2D / 3D view switch, to the right of Reset
VIEW_MODE_WIDTH = 50
VIEW_MODES = ['2D', '3D']
# Zoom buttons, at the right end of the graph panel's top row
ZOOM_BUTTON_WIDTH = 36
ZOOM_GAP = 6
ZOOM_IN_LEFT = GRAPH_WIDTH - MARGIN - ZOOM_BUTTON_WIDTH            # 644
ZOOM_OUT_LEFT = ZOOM_IN_LEFT - ZOOM_GAP - ZOOM_BUTTON_WIDTH        # 602
# The box shows coordinates from -range to +range. Zooming moves through
# this list; the cube stays the same size on screen.
ZOOM_RANGES = [1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100]
START_ZOOM_INDEX = 3        # start at -5 to 5
# Axis numbers go up in a "nice" step: the smallest of these that gives
# at most 4 numbers on each side of 0 (so range 5 -> 2, 4), like Desmos
NICE_STEPS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100]
MAX_TICKS_PER_SIDE = 4
MINOR_PER_MAJOR = 4         # light grid lines: 4 gaps between two numbers
NUMBER_OFFSET = 0.12        # numbers sit this fraction of the range away
TICK_FONT_SIZE = 12
TICK_ORIGIN_GAP = 14        # no numbers this close (px) to where axes cross
# Scrolling: zoom (or move the rows) one step per this much scrolling, so
# a trackpad, which sends many small scroll events, isn't too fast
SCROLL_PER_STEP = 3
GRAPH_AREA_TOP = RESET_TOP + RESET_HEIGHT + MARGIN      # room for the cube
GRAPH_AREA_BOTTOM = WINDOW_HEIGHT - MARGIN
# 3D view: cube units -> pixels around the center of the graph area
GRAPH_CENTER_X = GRAPH_WIDTH / 2                                # 350
GRAPH_CENTER_Y = (GRAPH_AREA_TOP + GRAPH_AREA_BOTTOM) / 2       # 376
# A cube corner is 5*sqrt(3) ~ 8.66 units from the origin, so at 34 px/unit
# the cube stays inside the 304 px half-height at ANY angle (8.66*34 ~ 294).
GRAPH_SCALE = 34
CUBE_HALF = 5               # the cube is drawn from -5 to 5 "cube units"
AXIS_LENGTH = 6             # axes poke slightly out of the cube
AXIS_LABEL_DISTANCE = 6.8   # where the X/Y/Z labels sit along each axis
# The starting view was chosen so no lines at the back of the cube fall on
# lines at the front, which would make it look flat
START_TURN = 253            # degrees around the Z axis
START_TILT = 27             # degrees the view tilts toward the viewer
DRAG_SENSITIVITY = 0.5      # degrees of rotation per pixel of mouse drag
MIN_TILT = -89              # stop just before looking straight up...
MAX_TILT = 89               # ...or straight down, so the view never flips
POINT_RADIUS = 5
SURFACE_STEPS = 20          # a surface is a 20 x 20 grid of little squares
# cmu_graphics takes about 0.05 ms per shape, so while the mouse is
# dragging we use only every 2nd grid point (10 x 10 bigger squares) to
# keep rotation smooth. The full grid comes back when the mouse is released.
DRAG_SURFACE_STRIDE = 2
SURFACE_OPACITY = 85        # a little see-through, so axes behind still show
# Shading: a square facing the light is bright, one seen edge-on is darker.
# The light comes from the viewer's upper left, written in view
# coordinates (horizontal, vertical, depth); negative depth = toward us.
LIGHT_DIRECTION = (-0.35, 0.55, -0.76)
DARKEST_SHADE = 0.6         # brightness of a square seen exactly edge-on
# Where a function stops having values (like the edge of the dome
# z = sqrt(9 - x^2 - y^2)), that edge is found by halving the gap this
# many times, so rims come out smooth instead of jagged.
DOMAIN_BISECTION_STEPS = 12
# Equations that are not z = (something), like spheres, are found on a
# 3D grid of points: 18 x 18 x 18 little cubes (9 x 9 x 9 while dragging)
IMPLICIT_STEPS = 18
IMPLICIT_DRAG_STEPS = 9
# The 8 corners of a little cube, as offsets (0 or 1 grid steps)
CUBE_CORNERS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
# The 12 edges of a cube, as pairs of CUBE_CORNERS indexes
CUBE_EDGES = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7),
              (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
MAX_SHAPES = 20000          # cmu_graphics' per-frame shape limit (see onAppStart)
STEPS_PER_SECOND = 10       # onStep only updates samples; 10 per second is plenty
# 2D view: the visible square is 2 * 280 px wide
GRAPH_2D_HALF = 280
CURVE_GRID_STEPS = 80       # 2D curves are found on an 80 x 80 grid
# Input panel content column
CONTENT_LEFT = PANEL_LEFT + MARGIN                      # 720
CONTENT_WIDTH = PANEL_WIDTH - 2 * MARGIN                # 460
CONTENT_RIGHT = CONTENT_LEFT + CONTENT_WIDTH            # 1180
# Input panel: top button row (Undo, Redo ... Shapes, Calculator)
TOP_BUTTON_TOP = RESET_TOP
TOP_BUTTON_HEIGHT = RESET_HEIGHT
UNDO_REDO_WIDTH = 80
UNDO_REDO_GAP = 10
CALCULATOR_WIDTH = 104
SHAPES_WIDTH = 84
TOOLS_WIDTH = 72
CALCULATOR_LEFT = CONTENT_RIGHT - CALCULATOR_WIDTH              # 1076
SHAPES_LEFT = CALCULATOR_LEFT - UNDO_REDO_GAP - SHAPES_WIDTH    # 982
TOOLS_LEFT = SHAPES_LEFT - UNDO_REDO_GAP - TOOLS_WIDTH          # 900
# Expression rows
ROWS_TOP = TOP_BUTTON_TOP + TOP_BUTTON_HEIGHT + 16      # 68
ROW_HEIGHT = 50
ROW_GAP = 10
ROW_CORNER = 12             # corner radius of the rounded row box
TOGGLE_LEFT = 12            # toggle switch position inside the row
TOGGLE_TOP = 9
TOGGLE_WIDTH = 34
TOGGLE_HEIGHT = 18
TOGGLE_LABEL_Y = 38         # "on"/"off" caption, measured from row top
TEXT_OFFSET = 62            # expression text starts this far into the row
REMOVE_SIZE = 18
REMOVE_PADDING = 6          # gap between × and the row's top-right corner
MESSAGE_HEIGHT = 18         # one line of error / note / results under a row
ROW_COLORS = ['crimson', 'royalBlue', 'seaGreen', 'darkOrange',
              'purple', 'teal']   # each new row takes the next color
# The red, green, blue amounts of each color, used to shade surfaces.
# 'slate' is not a row color: tangent planes are drawn in it.
COLOR_RGB = {'crimson': (220, 20, 60), 'royalBlue': (65, 105, 225),
             'seaGreen': (46, 139, 87), 'darkOrange': (255, 140, 0),
             'purple': (128, 0, 128), 'teal': (0, 128, 128),
             'slate': (112, 128, 160)}
MAX_ROW_CHARS = 60          # keeps typed text from running under the ×
LONG_ROW_CHARS = 32         # longer text is drawn smaller so it still fits
VERY_LONG_ROW_CHARS = 46    # and even smaller past this
# Sets, because the program often asks "is this in here?", and a set
# answers at once instead of looking through a list.
# Allowed pieces in an equation (TP0 rules + TP2 "other functions")
VALUE_NAMES = {'x', 'y', 'z', 'pi', 'e'}
FUNCTION_NAMES = {'sin', 'cos', 'tan', 'sqrt', 'ln',
                  'sec', 'cosec', 'cot', 'arcsin', 'arccos', 'arctan',
                  'abs', 'log', 'exp', 'asin', 'acos', 'atan', 'csc'}
OPERATORS = {'+', '-', '*', '/', '^'}
# Keypad: a 4-column table (no gaps), as in the sketch.
# None means "the key to my left also covers this cell".
KEY_COLUMNS = 4
KEY_LABELS = [
    ['sin',   'cos',  'tan', 'sqrt'],
    ['e',     'ln',   'other functions', None],
    ['pi',    '(',    ')',   ','],
    ['7',     '8',    '9',   '/'],
    ['4',     '5',    '6',   '*'],
    ['1',     '2',    '3',   '-'],
    ['0',     '.',    '^',   '+'],
    ['x',     'y',    'z',   '='],
    ['Enter', None,   None,  None],
]
KEY_HEIGHT = 38
# These symbols are tiny at the normal key font size, so draw them larger
SMALL_GLYPH_KEYS = [',', '.', '*', '-']
KEYPAD_HEIGHT = len(KEY_LABELS) * KEY_HEIGHT            # 342
KEYPAD_TOP = WINDOW_HEIGHT - MARGIN - KEYPAD_HEIGHT     # 338
# The expression list may use the space between the rows' top and the keypad
ROWS_BOTTOM = KEYPAD_TOP - MARGIN                       # 318
# Menus that open over the keypad (Tools, Shapes, Other functions)
MENU_TITLE_HEIGHT = 40
MENU_CLOSE_SIZE = 26
SHAPE_COLUMNS = 2
SHAPE_CELL_HEIGHT = 96
SHAPES = [                  # [name, equation], as in the Shapes sketch
    ['Bowl',   'z = x^2 + y^2'],
    ['Saddle', 'z = x^2 - y^2'],
    ['Plane',  'z = 0.5*x + 0.5*y'],
    ['Cone',   'z = sqrt(x^2 + y^2)'],
    ['Wave',   'z = sin(x)*cos(y)'],
    ['Dome',   'z = sqrt(9 - x^2 - y^2)'],
]
FUNCTION_COLUMNS = 4
FUNCTION_CELL_HEIGHT = 50
OTHER_FUNCTIONS = ['sec', 'cosec', 'cot', 'arcsin',
                   'arccos', 'arctan', 'abs', 'log']
TOOL_COLUMNS = 2
TOOL_CELL_HEIGHT = 50
TOOLS = [                   # [name, ready-made row], as in the Tools sketch
    ['Tangent line',    'tangent y = x^2 at 1'],
    ['Tangent plane',   'tangent z = x^2 + y^2 at (1, 2)'],
    ['Area',            'integral y = x^2 from 0 to 2'],
    ['Riemann sum',     'riemann y = x^2 from 0 to 2 with 8'],
    ['Revolve',         'revolve y = sqrt(x) from 0 to 4 around x'],
    ['Volume',          'integral z = x*y over x 0 to 2, y 0 to 1'],
    ['Level curves',    'level z = x^2 - y^2'],
    ['Critical points', 'critical z = cos(x) + cos(y)'],
    ['Polar curve',     'r = 3*sin(2*t)'],
    ['Polar surface',   'z = r^2*cos(2*t)/4'],
    ['Parametric curve',   '(3*cos(t), 3*sin(t), t/2)'],
    ['Parametric surface', '(u*cos(v)/2, u*sin(v)/2, v/2)'],
]
# A row starting with one of these words is a tool row
TOOL_WORDS = {'tangent', 'integral', 'riemann', 'revolve', 'level',
              'critical'}
# Tool settings
SLOPE_STEP = 0.0001         # the tiny h in (f(a + h) - f(a - h)) / 2h
SIMPSON_STRIPS = 60         # Simpson's rule uses this many strips (even)
MAX_RECTANGLES = 200        # most rectangles a Riemann sum may use
REVOLVE_STEPS = 20          # a solid of revolution: 20 pieces along the axis
REVOLVE_TURNS = 24          # ...times 24 around it (12 while dragging)
VOLUME_STEPS = 20           # volume under a surface: 20 x 20 Riemann sum
COLUMN_STEPS = 10           # ...drawn as 10 x 10 columns (fewer shapes)
LEVEL_STEPS = 40            # level curves are found on a 40 x 40 grid
LEVEL_COUNT = 6             # aim for about 6 level curves
CRITICAL_STARTS = 6         # Newton's method starts from a 7 x 7 grid
NEWTON_STEPS = 20           # most Newton steps from one start
PLANE_SIZE = 0.25           # tangent plane patch: 0.25 of the range each way
ARROW_SIZE = 0.35           # normal and gradient arrows, same idea
MAX_RESULTS_SHOWN = 3       # critical points listed under the row
CRITICAL_KINDS = ['max', 'min', 'saddle', 'unknown']
WALL_PIECES = 6             # a 2D tool in 3D: pieces along z
FLAT_OPACITY = 15           # a 3D tool in 2D: how solid each piece is
# Polar and parametric tools
VOLUME_OPACITY = 28         # the see-through surface over the columns
CURVE_STEPS = 200           # a curve is 200 short lines
PATCH_STEPS = 24            # a surface is 24 x 24 pieces (12 while dragging)
POLAR_SURFACE_RADIUS = 4    # polar z = f(r, t) is drawn for r from 0 to 4
MAX_FIT = 20                # zooming to fit ignores points past this
# Sliders. A number letter (a, b, ...) stands for a number in any row.
# A range letter is a variable that sweeps from the low end to the knob.
NUMBER_LETTERS = set('abcdfghijklmnopqsw')
RANGE_LETTERS = set('xtuv')
SLIDER_LOW, SLIDER_HIGH = -10, 10    # the ends if none are written
SLIDER_STEPS = 200          # about how many positions a knob has
SLIDER_STEP_SIZES = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10]
MAX_SAMPLES = 60            # saved samples; more than this are thrown away
SLIDER_HEIGHT = 28          # space under a row for its slider
SLIDER_TRACK = 250          # length of the line the knob moves on
TOOL_LINE_COLOR = rgb(40, 40, 40)
PLANE_COLOR = 'slate'
PLANE_2D_COLOR = rgb(112, 128, 160)      # the same color
# Calculator mode: separate rounded keys, as in the Calculator sketch
CALC_KEY_COLUMNS = 4
CALC_KEY_LABELS = [
    ['sin',   'cos', 'tan', 'sqrt'],
    ['pi',    '(',   ')',   'e'],
    ['7',     '8',   '9',   '/'],
    ['4',     '5',   '6',   '*'],
    ['1',     '2',   '3',   '-'],
    ['0',     '.',   '^',   '+'],
    ['Enter', None,  None,  None],
]
CALC_KEY_HEIGHT = 40
CALC_KEY_GAP = 6
CALC_KEYPAD_HEIGHT = (len(CALC_KEY_LABELS) * CALC_KEY_HEIGHT +
                      (len(CALC_KEY_LABELS) - 1) * CALC_KEY_GAP)    # 316
CALC_KEYPAD_TOP = WINDOW_HEIGHT - MARGIN - CALC_KEYPAD_HEIGHT       # 364
CALC_DISPLAY_TOP = ROWS_TOP
CALC_DISPLAY_HEIGHT = CALC_KEYPAD_TOP - MARGIN - CALC_DISPLAY_TOP   # 276
CALC_INPUT_HEIGHT = 44      # the line you type in, at the display's bottom
CALC_ENTRY_HEIGHT = 46      # one history entry: expression + result
MAX_CALC_CHARS = 40
# Colors
GRAPH_BG = 'white'
PANEL_BG = rgb(245, 246, 250)
BORDER = rgb(190, 195, 205)
BUTTON_FILL = rgb(228, 232, 240)
KEY_FILL = 'white'
ENTER_FILL = rgb(60, 110, 200)
SELECTED_BORDER = rgb(60, 110, 200)
TOGGLE_OFF_FILL = rgb(210, 214, 222)
PLACEHOLDER_TEXT = 'gray'
CUBE_COLOR = rgb(150, 155, 165)
FLOOR_GRID_COLOR = rgb(234, 236, 241)   # minor (light) grid lines
MAJOR_GRID_COLOR = rgb(205, 209, 217)   # major grid lines, at the numbers
BOX_2D_COLOR = rgb(200, 204, 212)
TICK_COLOR = rgb(105, 110, 120)     # gray axis numbers and tick marks
X_AXIS_COLOR = 'navy'
Y_AXIS_COLOR = 'gray'
Z_AXIS_COLOR = 'red'
PLACEHOLDER = 'Type an expression'
CALC_PLACEHOLDER = 'Type a calculation'
# Every boxed button: its name, and its rectangle (left, top, width, height)
BUTTONS = {
    'Reset': (RESET_LEFT, RESET_TOP, RESET_WIDTH, RESET_HEIGHT),
    '2D': (116, RESET_TOP, VIEW_MODE_WIDTH, RESET_HEIGHT),
    '3D': (172, RESET_TOP, VIEW_MODE_WIDTH, RESET_HEIGHT),
    '-': (ZOOM_OUT_LEFT, RESET_TOP, ZOOM_BUTTON_WIDTH, RESET_HEIGHT),
    '+': (ZOOM_IN_LEFT, RESET_TOP, ZOOM_BUTTON_WIDTH, RESET_HEIGHT),
    'Undo': (CONTENT_LEFT, TOP_BUTTON_TOP, UNDO_REDO_WIDTH,
             TOP_BUTTON_HEIGHT),
    'Redo': (CONTENT_LEFT + UNDO_REDO_WIDTH + UNDO_REDO_GAP, TOP_BUTTON_TOP,
             UNDO_REDO_WIDTH, TOP_BUTTON_HEIGHT),
    'Tools': (TOOLS_LEFT, TOP_BUTTON_TOP, TOOLS_WIDTH, TOP_BUTTON_HEIGHT),
    'Shapes': (SHAPES_LEFT, TOP_BUTTON_TOP, SHAPES_WIDTH, TOP_BUTTON_HEIGHT),
    'Calculator': (CALCULATOR_LEFT, TOP_BUTTON_TOP, CALCULATOR_WIDTH,
                   TOP_BUTTON_HEIGHT),
}
# The menus over the keypad. Each has its items [name, text put in the
# row], its columns and cell height, and font sizes for name and text.
MENUS = {
    'Tools': (TOOLS, TOOL_COLUMNS, TOOL_CELL_HEIGHT, 14, 10),
    'Shapes': (SHAPES, SHAPE_COLUMNS, SHAPE_CELL_HEIGHT, 16, 14),
    'Other functions': (OTHER_FUNCTIONS, FUNCTION_COLUMNS,
                        FUNCTION_CELL_HEIGHT, 16, None),
}

#############################################################
# Vectors, colors and points
#############################################################

def flat(app, x, y):
    # (x, y) as a point of the current view: on the floor (z = 0) in 3D
    if app.viewMode == '3D':
        return (x, y, 0)
    return (x, y)

def getCenter(polygon):
    # The average of a piece's corners
    total = [0, 0, 0]
    for point in polygon:
        for axis in range(3):
            total[axis] += point[axis] / len(polygon)
    return tuple(total)

def subtract(u, v):
    return (u[0] - v[0], u[1] - v[1], u[2] - v[2])

def crossProduct(u, v):
    return (u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0])

def dotProduct(u, v):
    return u[0] * v[0] + u[1] * v[1] + u[2] * v[2]

def getShade(colorName, brightness):
    # The row's color made darker by brightness (1 = full color)
    red, green, blue = COLOR_RGB[colorName]
    return (int(red * brightness), int(green * brightness),
            int(blue * brightness))

def turnPoint(point, angle, axis):
    # Turns the curve point (x, y) (on the floor) by angle around an axis:
    #   around x: its distance y from the x axis sweeps a circle in y, z
    #   around y: its distance x from the y axis sweeps a circle in x, z
    x, y = point
    if axis == 'x':
        return (x, y * math.cos(angle), y * math.sin(angle))
    return (x * math.cos(angle), y, x * math.sin(angle))

#############################################################
# 3D geometry and projection
#############################################################

def makeCubeGeometry():
    # 8 corners: every combination of -5 and 5 for x, y, z
    corners = []
    for x in [-CUBE_HALF, CUBE_HALF]:
        for y in [-CUBE_HALF, CUBE_HALF]:
            for z in [-CUBE_HALF, CUBE_HALF]:
                corners.append((x, y, z))
    # 12 edges: pairs of corners that differ in exactly one coordinate
    edges = []
    for i in range(len(corners)):
        for j in range(i + 1, len(corners)):
            differences = 0
            for k in range(3):
                if corners[i][k] != corners[j][k]:
                    differences += 1
            if differences == 1:
                edges.append((i, j))
    return corners, edges

def getViewCoordinates(app, point):
    # Turns a point in CUBE UNITS (x, y, z) into view coordinates
    # (horizontal, vertical, depth). Depth grows away from the viewer.
    #   1. turn the point around the Z axis by app.turnAngle,
    #   2. tilt the view toward the viewer by app.tiltAngle.
    # (This only rotates, so it also works for a direction, like a
    # surface's normal.)
    x, y, z = point
    turn = math.radians(app.turnAngle)
    tilt = math.radians(app.tiltAngle)
    # 1. Turn around the Z axis (z is unchanged)
    x1 = x * math.cos(turn) - y * math.sin(turn)
    y1 = x * math.sin(turn) + y * math.cos(turn)
    z1 = z
    # 2. Tilt the view: x1 stays horizontal; y1 and z1 mix into
    #    vertical (screen up) and depth (into the screen)
    horizontal = x1
    vertical = y1 * math.sin(tilt) + z1 * math.cos(tilt)
    depth = y1 * math.cos(tilt) - z1 * math.sin(tilt)
    return (horizontal, vertical, depth)

def projectPoint(app, point):
    # Turns a point in CUBE UNITS (x, y, z) into screen pixels.
    # Algorithm (TP0 core algorithm 2): rotate it into view coordinates,
    # drop the depth, scale to pixels, and move it to the graph center.
    # Screen y grows downward, so subtract vertical.
    horizontal, vertical, depth = getViewCoordinates(app, point)
    return (GRAPH_CENTER_X + GRAPH_SCALE * horizontal,
            GRAPH_CENTER_Y - GRAPH_SCALE * vertical)

def getViewRange(app):
    # The box shows graph coordinates from -range to +range
    return ZOOM_RANGES[app.zoomIndex]

def getTickStep(app):
    # The smallest nice step that gives at most MAX_TICKS_PER_SIDE numbers
    # on each side of 0
    return getNiceStep(getViewRange(app) / MAX_TICKS_PER_SIDE)

def getNiceStep(smallest):
    # The first step in NICE_STEPS that is at least `smallest`
    for step in NICE_STEPS:
        if step >= smallest:
            return step
    return NICE_STEPS[-1]

def getTickValues(app):
    # The axis numbers: step, 2*step, ... up to the range, and the same
    # below 0 (0 itself is skipped; the axes cross there)
    step = getTickStep(app)
    viewRange = getViewRange(app)
    values = []
    k = 1
    while k * step <= viewRange + 0.000001:
        # 3 * 0.1 is 0.30000000000000004 in Python, but formatNumber
        # prints it as 0.3, so no rounding is needed (cmu_graphics also
        # blocks Python's round)
        value = k * step
        values.append(value)
        values.append(-value)
        k += 1
    return values

def getMinorValues(app):
    # Where the light grid lines go: MINOR_PER_MAJOR gaps between numbers
    step = getTickStep(app) / MINOR_PER_MAJOR
    viewRange = getViewRange(app)
    values = []
    k = 1
    while k * step <= viewRange + 0.000001:
        values.append(k * step)
        values.append(-k * step)
        k += 1
    return values

def toCubeUnits(app, point):
    # Zoom: graph coordinates -> cube units. At range 5 nothing changes;
    # at range 10 every coordinate is halved, so twice as much fits.
    factor = CUBE_HALF / getViewRange(app)
    x, y, z = point
    return (x * factor, y * factor, z * factor)

def project(app, point):
    # Screen pixels of a point in graph coordinates: (x, y, z) in the 3D
    # view (zoom first, then rotate), or (x, y) in the 2D view
    if len(point) == 3:
        return projectPoint(app, toCubeUnits(app, point))
    return project2D(app, point[0], point[1])

def isInsideBox(app, point):
    # True if every coordinate is between -range and +range
    viewRange = getViewRange(app)
    for value in point:
        if value < -viewRange or value > viewRange:
            return False
    return True

#############################################################
# 2D projection (2D mode)
#############################################################

def project2D(app, x, y):
    # Turns a 2D graph point (x, y) into screen pixels.
    # Algorithm: spin the point around the origin by app.spinAngle,
    # scale so that -range..range fills the 2D square, then move it to
    # the graph center. Screen y grows downward, so subtract.
    scale = GRAPH_2D_HALF / getViewRange(app)
    spin = math.radians(app.spinAngle)
    spunX = x * math.cos(spin) - y * math.sin(spin)
    spunY = x * math.sin(spin) + y * math.cos(spin)
    screenX = GRAPH_CENTER_X + scale * spunX
    screenY = GRAPH_CENTER_Y - scale * spunY
    return (screenX, screenY)

#############################################################
# Input parsing (pure functions: text in, result out)
#############################################################

class InputError(Exception):
    # Raised anywhere while reading a row, with the message to show under
    # it. Row.read (or the calculator) catches it, so the functions in
    # between don't have to pass error messages along.
    pass

def isNumber(s):
    # True for a signed integer or decimal such as 3, -2.5, +.5, 4.
    # Rejects things float() would accept, like 'inf', 'nan', or '1e5'.
    if s != '' and s[0] in '+-':
        s = s[1:]
    digitCount = 0
    dotCount = 0
    for c in s:
        if c.isdigit():
            digitCount += 1
        elif c == '.':
            dotCount += 1
        else:
            return False
    return digitCount > 0 and dotCount <= 1

def parsePoint(text):
    # Returns a tuple (x, y, z).
    # Any size of number is allowed: points outside the box are stored
    # and appear when you zoom out.
    s = text.strip()
    if s.startswith('point'):
        s = s[len('point'):].strip()
    if s == '':
        raise InputError('Type a point like (1, 2, 3)')
    if not (s.startswith('(') and s.endswith(')')):
        raise InputError('A point needs ( and ) around its coordinates')
    inside = s[1:-1]
    parts = inside.split(',')
    if len(parts) != 3:
        raise InputError(f'A point needs 3 coordinates, not {len(parts)}')
    coords = []
    for part in parts:
        part = part.strip()
        if part == '':
            raise InputError('A coordinate is missing')
        if not isNumber(part):           # like pi/2, or a slider's (2.5)
            value = parseConstant(part)
            coords.append(value)
        elif '.' in part:
            coords.append(float(part))
        else:
            coords.append(int(part))     # keep 1 as 1, not 1.0, for labels
    return tuple(coords)

def tokenize(text):
    # Splits text into pieces (numbers, names, symbols) and checks each
    # piece against the allowed list. Returns a list of strings.
    # Algorithm: walk through the text one character at a time.
    #   digit or '.'  -> read the whole number
    #   letter        -> read the whole word (x, sin, arctan, ...)
    #   + - * / ^ ( ) = -> one-character piece
    #   space         -> skip
    tokens = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == ' ':
            i += 1
        elif c.isdigit() or c == '.':
            j = i
            while j < len(text) and (text[j].isdigit() or text[j] == '.'):
                j += 1
            number = text[i:j]
            if not isNumber(number):
                raise InputError(f'"{number}" is not a number')
            tokens.append(number)
            i = j
        elif c.isalpha():
            j = i
            while j < len(text) and text[j].isalpha():
                j += 1
            word = text[i:j]
            if word not in VALUE_NAMES and word not in FUNCTION_NAMES:
                if allLettersAreVariables(word):
                    tokens.extend(word)
                    i = j
                    continue
                if len(word) == 1 and word in NUMBER_LETTERS:
                    raise InputError(f'Add a row like {word} = 1 to use '
                                     f'"{word}"')
                raise InputError(f'"{word}" is not allowed')
            tokens.append(word)
            i = j
        elif c in OPERATORS or c in ['(', ')', '=']:
            tokens.append(c)
            i += 1
        else:
            raise InputError(f'"{c}" is not allowed')
    # Insert products in 2xy, 2sin(x), x(y+1) and (x+1)(y-1).
    result = []
    for token in tokens:
        if result and result[-1] != '=' and token != '=':
            prev = result[-1]
            if (getTokenKind(prev) in ('value', ')') and
                    getTokenKind(token) in ('value', 'function', '(') and
                    not (isNumber(prev) and isNumber(token))):
                result.append('*')
        result.append(token)
    return result

def allLettersAreVariables(word):
    for c in word:
        if c not in 'xyz':
            return False
    return True

def getTokenKind(token):
    if token in FUNCTION_NAMES:
        return 'function'
    elif token in OPERATORS:
        return 'operator'
    elif token == '(' or token == ')':
        return token
    else:
        return 'value'           # a number, x, y, z, pi, or e

def checkExpression(tokens):
    # Checks the order of the pieces on one side of '='.
    # Raises an InputError if it isn't well formed.
    # Algorithm: look at each piece together with the piece before it.
    #   - after a function name there must be '('
    #   - a value, function, or '(' may not follow a value or ')'
    #   - ')' must follow a value or ')', and must match an open '('
    #   - * / ^ must follow a value or ')'; + and - may also be signs
    #   - the expression must end with a value or ')', with all '(' closed
    previousKind = None
    previous = None
    depth = 0                    # how many '(' are still open
    for token in tokens:
        kind = getTokenKind(token)
        if previousKind == 'function' and token != '(':
            raise InputError(f'{previous} needs ( right after it')
        if kind == 'value' or kind == 'function' or kind == '(':
            if previousKind == 'value' or previousKind == ')':
                raise InputError(f'Put an operator before "{token}"')
            if kind == '(':
                depth += 1
        elif kind == ')':
            if previousKind != 'value' and previousKind != ')':
                raise InputError('Something is missing before ")"')
            depth -= 1
            if depth < 0:
                raise InputError('Too many )')
        elif kind == 'operator':
            isSign = (token == '+' or token == '-')
            afterValue = (previousKind == 'value' or previousKind == ')')
            if not afterValue and not isSign:
                raise InputError(f'Something is missing before "{token}"')
        previousKind = kind
        previous = token
    if previousKind != 'value' and previousKind != ')':
        raise InputError('The expression is incomplete')
    if depth > 0:
        raise InputError('Missing )')

def parseEquation(text):
    # Returns (leftTokens, rightTokens) as tuples.
    # "func expr" with no '=' means z = expr.
    s = text.strip()
    startsWithFunc = s.startswith('func')
    if startsWithFunc:
        s = s[len('func'):].strip()
    if s == '':
        raise InputError('Type an equation after func')
    tokens = tokenize(s)
    equalsCount = tokens.count('=')
    if equalsCount > 1:
        raise InputError('Use only one =')
    if equalsCount == 0:
        left, right = ['z'], tokens
    else:
        split = tokens.index('=')
        left, right = tokens[:split], tokens[split + 1:]
        if left == [] or right == []:
            raise InputError('One side of = is empty')
    checkExpression(left)
    checkExpression(right)
    return (tuple(left), tuple(right))

def getFirstWord(text):
    # The letters at the start of text: "tangent y = x^2" -> "tangent"
    i = 0
    while i < len(text) and text[i].isalpha():
        i += 1
    return text[:i]

def parseConstant(text):
    # A number written as an expression, like 2, -1.5, pi/2 or sqrt(2).
    # Returns its value. Used by the tools and the
    # calculator, with the same tokenize / checkExpression / evaluate.
    tokens = tokenize(text)
    if tokens == []:
        raise InputError('A number is missing')
    for name in ['x', 'y', 'z']:
        if name in tokens:
            raise InputError(f'"{name}" can\'t be used in a number')
    if '=' in tokens:
        raise InputError('A number can\'t have =')
    checkExpression(tokens)
    value = evaluate(tokens, None, None)
    if value == None:
        raise InputError('No value (for example, dividing by 0)')
    return value

#############################################################
# Evaluating an expression (TP1 proposal core algorithm 2)
#
# The pieces from tokenize are worked out with the normal order of
# operations, from lowest to highest priority:
#     sum      :  product (+ or -) product ...
#     product  :  signed  (* or /) signed ...
#     signed   :  - signed   or   + signed   or   power
#     power    :  atom ^ signed            (2^3^2 means 2^(3^2))
#     atom     :  number, x, y, pi, e, ( sum ), or function( sum )
# Each read... function starts at position i, reads one part, and
# returns (value, position just after that part).
# If there is no value (dividing by 0, sqrt of a negative, ...),
# evaluate returns None so the graph skips that point.
#############################################################

def evaluate(tokens, x, y):
    # Returns the value of the expression at (x, y), or None.
    # Python raises an error for "no value" cases; we turn those into None.
    try:
        value, i = readSum(tokens, 0, x, y)
    except (ZeroDivisionError, ValueError, OverflowError):
        return None
    if not math.isfinite(value):
        return None
    return value

def readSum(tokens, i, x, y):
    value, i = readProduct(tokens, i, x, y)
    while i < len(tokens) and tokens[i] in ['+', '-']:
        operator = tokens[i]
        right, i = readProduct(tokens, i + 1, x, y)
        if operator == '+':
            value = value + right
        else:
            value = value - right
    return value, i

def readProduct(tokens, i, x, y):
    value, i = readSigned(tokens, i, x, y)
    while i < len(tokens) and tokens[i] in ['*', '/']:
        operator = tokens[i]
        right, i = readSigned(tokens, i + 1, x, y)
        if operator == '*':
            value = value * right
        else:
            value = value / right        # dividing by 0 raises an error
    return value, i

def readSigned(tokens, i, x, y):
    # A leading - or + applies to everything after it at this level,
    # so -x^2 means -(x^2), like on paper
    if tokens[i] == '-':
        value, i = readSigned(tokens, i + 1, x, y)
        return -value, i
    if tokens[i] == '+':
        return readSigned(tokens, i + 1, x, y)
    return readPower(tokens, i, x, y)

def readPower(tokens, i, x, y):
    base, i = readAtom(tokens, i, x, y)
    if i < len(tokens) and tokens[i] == '^':
        exponent, i = readSigned(tokens, i + 1, x, y)
        # math.pow raises an error for things like (-8)^0.5
        return math.pow(base, exponent), i
    return base, i

def readAtom(tokens, i, x, y):
    token = tokens[i]
    if token == '(':
        value, i = readSum(tokens, i + 1, x, y)
        return value, i + 1              # skip the ')'
    if token in FUNCTION_NAMES:
        # function name, then '(', then the inside, then ')'
        inside, i = readSum(tokens, i + 2, x, y)
        return applyFunction(token, inside), i + 1
    return getValueOf(token, x, y), i + 1

def getValueOf(token, x, y):
    # A single value: a variable, a constant, or a number
    if token == 'x' or token == 'y':
        variableValue = x if token == 'x' else y
        if variableValue == None:        # e.g. x typed into the calculator
            raise ValueError
        return variableValue
    if token == 'z':
        raise ValueError                 # z is never evaluated
    if token == 'pi':
        return math.pi
    if token == 'e':
        return math.e
    return float(token)

def applyFunction(name, value):
    # The math library raises ValueError when there is no value,
    # e.g. sqrt(-1), ln(0), arcsin(2); 1/0 raises ZeroDivisionError.
    if name == 'exp':
        return math.exp(value)
    if name == 'sin':
        return math.sin(value)
    elif name == 'cos':
        return math.cos(value)
    elif name == 'tan':
        return math.tan(value)
    elif name == 'sqrt':
        return math.sqrt(value)
    elif name == 'ln':
        return math.log(value)
    elif name == 'sec':
        return 1 / math.cos(value)
    elif name in ('cosec', 'csc'):
        return 1 / math.sin(value)
    elif name == 'cot':
        return math.cos(value) / math.sin(value)
    elif name in ('arcsin', 'asin'):
        return math.asin(value)
    elif name in ('arccos', 'acos'):
        return math.acos(value)
    elif name in ('arctan', 'atan'):
        return math.atan(value)
    elif name == 'abs':
        return abs(value)
    elif name == 'log':
        return math.log10(value)

def formatNumber(value):
    # Whole numbers print without ".0"; others with up to 10 digits
    if value == int(value) and abs(value) < 10**15:
        return str(int(value))
    return f'{value:.10g}'

#############################################################
# Which equations can be drawn
#
# 3D draws every equation that uses x, y or z:
#   - z = (something with x and y), with z alone on either side, is a
#     "surface": z is worked out for each x and y (fast and smooth),
#   - anything else (x^2 + y^2 + z^2 = 9, x = 2, ...) is "implicit": the
#     surface is every point where (left side) - (right side) = 0.
# 2D draws every equation that uses x or y: z is set to 0, and the curve
# is every point (x, y) where the two sides are equal.
#############################################################

def usesAny(tokens, names):
    for token in tokens:
        if token in names:
            return True
    return False

def getSurfaceSide(equation):
    # z = f(x, y): if one side is just z and the other side has no z,
    # return that other side. Otherwise None.
    left, right = equation
    if left == ('z',) and not usesAny(right, ['z']):
        return right
    if right == ('z',) and not usesAny(left, ['z']):
        return left
    return None

def getDifference(equation):
    # "left = right" becomes the expression (left) - (right).
    # The equation is true exactly where this equals 0.
    left, right = equation
    return tuple(['('] + list(left) + [')', '-', '('] + list(right) + [')'])

def getFlatFunction(equation):
    # For 2D: the difference with every z replaced by 0.
    # Example: x^2 + y^2 + z^2 = 9  ->  (x^2 + y^2 + 0^2) - (9)
    # Returns None if the equation has no x and no y (nothing to draw).
    left, right = equation
    if not usesAny(left + right, ['x', 'y']):
        return None
    return tuple(replaceZ(getDifference(equation), '0'))

def replaceZ(tokens, valueToken):
    # A copy of tokens with every z replaced by valueToken (a number)
    result = []
    for token in tokens:
        if token == 'z':
            result.append(valueToken)
        else:
            result.append(token)
    return result

def getDrawPlan(app, equation):
    # How to draw an equation in the current mode: (kind, tokens) where
    # kind is 'surface', 'implicit' or 'curve'; or None if it can't be drawn
    if app.viewMode == '2D':
        flat = getFlatFunction(equation)
        if flat == None:
            return None
        return ('curve', flat)
    side = getSurfaceSide(equation)
    if side != None:
        return ('surface', side)
    left, right = equation
    if usesAny(left + right, ['x', 'y', 'z']):
        return ('implicit', getDifference(equation))
    return None

def getRowEquation(app, row):
    # The equation to draw for a row, or None. A tool row draws its
    # function, if it has one.
    if row.tool != None:
        return row.tool.equation
    return row.equation

#############################################################
# Sampling and clipping (TP1 proposal core algorithm 1)
#############################################################

def sampleGrid(tokens, viewRange, steps):
    # Works out the expression on a (steps + 1) x (steps + 1) grid of
    # points across the box. values[i][j] is its value at
    #     x = -range + i * step,   y = -range + j * step
    # (or None where there is no value).
    step = 2 * viewRange / steps
    values = []
    for i in range(steps + 1):
        x = -viewRange + i * step
        column = []
        for j in range(steps + 1):
            column.append(evaluate(tokens, x, -viewRange + j * step))
        values.append(column)
    return values

def sampleSurface(tokens, viewRange):
    # Picks a grid of (SURFACE_STEPS + 1) x (SURFACE_STEPS + 1) x, y values
    # across the box and works out z at each one.
    # Returns {'grid': grid, 'rim': rimPieces}, where grid[i][j] is z at
    #     x = -range + i * step,   y = -range + j * step
    # (or None where there is no value), and rimPieces are the parts of
    # grid squares at the edge of where the function has values.
    step = 2 * viewRange / SURFACE_STEPS
    grid = sampleGrid(tokens, viewRange, SURFACE_STEPS)
    rim = []
    for i in range(SURFACE_STEPS):
        for j in range(SURFACE_STEPS):
            corners = getGridSquare(grid, i, j, viewRange, step)
            if hasSomeValues(corners):
                rim.append(getPartWithValues(tokens, corners))
    return {'grid': grid, 'rim': rim}

def hasSomeValues(corners):
    # True if some corners have a value and some don't (an edge square)
    withValue = 0
    for corner in corners:
        if corner[2] != None:
            withValue += 1
    return 0 < withValue < len(corners)

def getPartWithValues(tokens, corners):
    # The part of a grid square where the function has values.
    # Algorithm: walk around the square; keep each corner that has a
    # value, and on each edge from a corner with a value to one without,
    # add the point where the values stop (found by findDomainEdge).
    polygon = []
    for k in range(len(corners)):
        current = corners[k]
        following = corners[(k + 1) % len(corners)]
        if current[2] != None:
            polygon.append(current)
        if (current[2] == None) != (following[2] == None):
            polygon.append(findDomainEdge(tokens, current, following))
    return polygon

def findDomainEdge(tokens, start, end):
    # One of start / end (each (x, y, value)) has a value and the other
    # doesn't. Finds (x, y, value) near where the values stop.
    # Algorithm (bisection): look at the middle of the gap. If it has a
    # value, the edge is in the far half; otherwise in the near half.
    # Each step halves the gap.
    if start[2] != None:
        good, bad = start, end
    else:
        good, bad = end, start
    goodX, goodY = good[0], good[1]
    badX, badY = bad[0], bad[1]
    for step in range(DOMAIN_BISECTION_STEPS):
        middleX = (goodX + badX) / 2
        middleY = (goodY + badY) / 2
        if evaluate(tokens, middleX, middleY) != None:
            goodX, goodY = middleX, middleY
        else:
            badX, badY = middleX, middleY
    return (goodX, goodY, evaluate(tokens, goodX, goodY))

def sampleFlatCurve(tokens, viewRange):
    # 2D: finds the curve where the expression equals 0 ("marching
    # squares"). Returns a list of short line pieces ((x0, y0), (x1, y1)).
    # Algorithm:
    #   1. work out the expression on a grid of points across the square,
    #   2. in each little grid square, find where the curve crosses its
    #      edges (where the value changes from negative to positive),
    #   3. join those crossing points with a line.
    step = 2 * viewRange / CURVE_GRID_STEPS
    values = sampleGrid(tokens, viewRange, CURVE_GRID_STEPS)
    pieces = []
    for i in range(CURVE_GRID_STEPS):
        for j in range(CURVE_GRID_STEPS):
            corners = getGridSquare(values, i, j, viewRange, step)
            pieces += getCurvePiecesInSquare(tokens, corners, step)
    return pieces

def getGridSquare(values, i, j, viewRange, step):
    # The 4 corners (x, y, value) of grid square (i, j), going around it
    x0 = -viewRange + i * step
    y0 = -viewRange + j * step
    x1 = x0 + step
    y1 = y0 + step
    return [(x0, y0, values[i][j]), (x1, y0, values[i + 1][j]),
            (x1, y1, values[i + 1][j + 1]), (x0, y1, values[i][j + 1])]

def getCurvePiecesInSquare(tokens, corners, step):
    # The curve enters and leaves a square where an edge changes sign, or
    # where the function stops having values while it is about 0 (like
    # the rim of the dome with z = 0).
    # 2 crossings -> one piece; 4 crossings -> two pieces (a saddle).
    crossings = []
    for k in range(4):
        start = corners[k]
        end = corners[(k + 1) % 4]
        if start[2] != None and end[2] != None:
            crossing = findCrossing(tokens, start, end)
        elif start[2] != None or end[2] != None:
            crossing = findEdgeCrossing(tokens, start, end, step)
        else:
            crossing = None
        if crossing != None:
            crossings.append(crossing)
    return joinCrossings(crossings)

def joinCrossings(crossings):
    # 2 crossings -> one line piece; 4 -> two pieces
    if len(crossings) == 2:
        return [(crossings[0], crossings[1])]
    if len(crossings) == 4:
        return [(crossings[0], crossings[1]), (crossings[2], crossings[3])]
    return []

def findCrossing(tokens, start, end):
    # Where the value is 0 along one edge, or None.
    # The values at the two ends must have opposite signs. Assuming the
    # value changes evenly along the edge, it is 0 at the fraction
    # t = startValue / (startValue - endValue).
    x0, y0, value0 = start
    x1, y1, value1 = end
    if (value0 < 0) == (value1 < 0):
        return None
    t = value0 / (value0 - value1)
    x = x0 + t * (x1 - x0)
    y = y0 + t * (y1 - y0)
    # A real crossing has a value near 0 there. A jump (like tan(x) near
    # pi/2, or 1/x near 0) also changes sign, but the value there is
    # still large, so it is not drawn.
    check = evaluate(tokens, x, y)
    if check == None or abs(check) > (abs(value0) + abs(value1)) / 4:
        return None
    return (x, y)

def findEdgeCrossing(tokens, start, end, step):
    # The curve also passes where the values stop, if the value there is
    # about 0 (closer to 0 than one grid step)
    x, y, value = findDomainEdge(tokens, start, end)
    # (right at the edge, rounding can leave no value at all)
    if value != None and abs(value) <= step:
        return (x, y)
    return None

def sampleImplicitSurface(tokens, viewRange, steps):
    # 3D surface where the expression equals 0 ("marching cubes").
    # Returns a list of flat pieces (each a list of 3 to 6 points).
    # Algorithm:
    #   1. work out the expression on a 3D grid of points in the box,
    #   2. in each little cube, the surface crosses every edge whose two
    #      ends have opposite signs (one inside, one outside),
    #   3. those crossing points go around one flat piece: put them in
    #      order around their center and that is the piece.
    step = 2 * viewRange / steps
    values = []                          # values[k][i][j] at height k
    for k in range(steps + 1):
        z = -viewRange + k * step
        tokensAtZ = replaceZ(tokens, repr(z))    # put this z in once
        values.append(sampleGrid(tokensAtZ, viewRange, steps))
    pieces = []
    for i in range(steps):
        for j in range(steps):
            for k in range(steps):
                pieces += getCubePieces(values, i, j, k, viewRange, step)
    return pieces

def getCubePieces(values, i, j, k, viewRange, step):
    # The surface pieces inside the little cube whose lowest corner is
    # grid point (i, j, k)
    corners = []
    for (di, dj, dk) in CUBE_CORNERS:
        point = (-viewRange + (i + di) * step, -viewRange + (j + dj) * step,
                 -viewRange + (k + dk) * step)
        value = values[k + dk][i + di][j + dj]
        if value == None:
            return []                    # no value at a corner: skip
        corners.append((point, value))
    # The surface crosses each edge whose ends have opposite signs. The
    # value changes evenly along an edge, so it is 0 at this fraction t.
    points = []
    for (a, b) in CUBE_EDGES:
        pointA, valueA = corners[a]
        pointB, valueB = corners[b]
        if (valueA < 0) != (valueB < 0):
            t = valueA / (valueA - valueB)
            points.append(pointBetween(pointA, pointB, t))
    # More than 6 points only if the surface passes through this cube
    # twice; that was never seen in testing, so the cube is simply skipped
    if points == [] or len(points) > 6:
        return []
    return [orderAroundCenter(points, getCubeGradient(corners))]

def getCubeGradient(corners):
    # Which way the value grows across the cube, from its corner values:
    # (top corners - bottom corners) in each direction. The surface piece
    # is roughly flat and faces this way.
    gradient = [0, 0, 0]
    for index in range(len(corners)):
        offsets = CUBE_CORNERS[index]
        value = corners[index][1]
        for axis in range(3):
            if offsets[axis] == 1:
                gradient[axis] += value
            else:
                gradient[axis] -= value
    return tuple(gradient)

def orderAroundCenter(points, facing):
    # Puts the points of a flat piece in order going around it.
    # Algorithm: make two directions u and v that lie in the piece (both
    # at right angles to `facing`, using cross products), then sort the
    # points by their angle around the center, measured with u and v.
    center = getCenter(points)
    helper = (1, 0, 0)
    if abs(facing[0]) > abs(facing[1]):
        helper = (0, 1, 0)
    u = crossProduct(facing, helper)
    v = crossProduct(facing, u)
    withAngles = []
    for point in points:
        offset = subtract(point, center)
        angle = math.atan2(dotProduct(offset, v), dotProduct(offset, u))
        withAngles.append((angle, point))
    withAngles.sort()
    ordered = []
    for (angle, point) in withAngles:
        ordered.append(point)
    return ordered

def getSampleKey(app, kind, side, steps=None):
    # Samples depend on the kind of drawing, the expression, the zoom
    # range, and (for implicit surfaces) the grid size
    return (kind, side, getViewRange(app), steps)

def sampleLevelCurves(tokens, levels, viewRange):
    # Marching squares, as for 2D curves, but on ONE grid of values that
    # is reused for every level. Returns a list of (levelIndex, start, end).
    step = 2 * viewRange / LEVEL_STEPS
    grid = sampleGrid(tokens, viewRange, LEVEL_STEPS)
    pieces = []
    for levelIndex in range(len(levels)):
        for i in range(LEVEL_STEPS):
            for j in range(LEVEL_STEPS):
                corners = getGridSquare(grid, i, j, viewRange, step)
                for (start, end) in getLevelPiecesInSquare(corners,
                                                           levels[levelIndex]):
                    pieces.append((levelIndex, start, end))
    return pieces

def getLevelPiecesInSquare(corners, level):
    # Like getCurvePiecesInSquare, but the values are already known: the
    # curve crosses an edge where the value passes `level`, at the
    # fraction t = (level - value0) / (value1 - value0) along it
    crossings = []
    for k in range(4):
        x0, y0, value0 = corners[k]
        x1, y1, value1 = corners[(k + 1) % 4]
        if (value0 != None and value1 != None and
            (value0 < level) != (value1 < level)):
            t = (level - value0) / (value1 - value0)
            crossings.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    return joinCrossings(crossings)

def pointBetween(start, end, t):
    # The point a fraction t of the way from start to end (t from 0 to 1)
    result = []
    for k in range(len(start)):
        result.append(start[k] + t * (end[k] - start[k]))
    return tuple(result)

def isOnKeptSide(value, limit, keepBelow):
    if keepBelow:
        return value <= limit
    return value >= limit

def clipPolygonSide(points, axis, limit, keepBelow):
    # Cuts a polygon with one flat wall (coordinate `axis` = limit) and
    # keeps the part below it (keepBelow) or above it.
    # Algorithm: walk around the polygon edge by edge:
    #   - keep each corner that is on the kept side,
    #   - where an edge crosses the wall, add the point where it crosses.
    result = []
    for k in range(len(points)):
        current = points[k]
        following = points[(k + 1) % len(points)]
        currentIn = isOnKeptSide(current[axis], limit, keepBelow)
        followingIn = isOnKeptSide(following[axis], limit, keepBelow)
        if currentIn:
            result.append(current)
        if currentIn != followingIn:
            t = (limit - current[axis]) / (following[axis] - current[axis])
            result.append(pointBetween(current, following, t))
    return result

def clipPolygonToRange(points, axis, viewRange):
    # Keeps the part of a polygon between -range and +range: cut with
    # the top wall of the box, then with the bottom wall
    points = clipPolygonSide(points, axis, viewRange, True)
    if points == []:
        return []
    return clipPolygonSide(points, axis, -viewRange, False)

def jumpsAcrossBox(values, viewRange):
    # True if some value is above the box and another below it. That
    # happens at a jump like tan(x) near pi/2; we don't fill across it.
    return max(values) > viewRange and min(values) < -viewRange

#############################################################
# The math the tools use (TP3 core algorithms)
#############################################################

def stretch(app, points):
    # 3D walls standing on a 2D path: the path stretched along z, from the
    # bottom of the box to the top, in WALL_PIECES pieces (smaller pieces
    # sort better). Steps that jump or have no value are left out.
    viewRange = getViewRange(app)
    height = 2 * viewRange / WALL_PIECES
    polygons = []
    for k in range(len(points) - 1):
        start, end = points[k], points[k + 1]
        if (start != None and end != None and start != end and
            math.dist(start, end) <= 2 * viewRange):
            for m in range(WALL_PIECES):
                low = -viewRange + m * height
                high = low + height
                polygons.append([(start[0], start[1], low),
                                 (end[0], end[1], low),
                                 (end[0], end[1], high),
                                 (start[0], start[1], high)])
    return polygons

def splitLine(start, end, count):
    # count + 1 evenly spaced points from start to end
    points = []
    for k in range(count + 1):
        points.append(pointBetween(start, end, k / count))
    return points

def evaluateAll(sides, x, y):
    # The values of several expressions at (x, y) as a tuple, or None if
    # one of them has no value
    point = []
    for side in sides:
        value = evaluate(side, x, y)
        if value == None:
            return None
        point.append(value)
    return tuple(point)

# ---------- polar and parametric curves and surfaces ----------

def jumps(points):
    # True if some step is missing or longer than MAX_FIT, as in r = tan(t)
    for k in range(len(points) - 1):
        start, end = points[k], points[k + 1]
        if start == None or end == None or math.dist(start, end) > MAX_FIT:
            return True
    return False

def getCurveLength(points):
    # Adds up the straight distances between neighbouring points
    total = 0
    for k in range(len(points) - 1):
        if points[k] != None and points[k + 1] != None:
            total += math.dist(points[k], points[k + 1])
    return total

def getFitExtent(points):
    # How far out the points go (for zoomToFit), or None if there are
    # none. Parts that shoot off past MAX_FIT are ignored.
    biggest = None
    for point in points:
        if point != None:
            extent = min(getExtent(point), MAX_FIT)
            if biggest == None or extent > biggest:
                biggest = extent
    return biggest

# ---------- showing numbers ----------

def formatShort(value):
    # Results show 4 significant digits: 2.6666 -> 2.667. Tiny values
    # (like -0.0000001, left over from rounding) show as 0.
    if abs(value) < 0.0000001:
        return '0'
    return f'{value:.4g}'

def formatVector(values):
    # (1.5, -2) style text for a point or a direction
    parts = []
    for value in values:
        parts.append(formatShort(value))
    return '(' + ', '.join(parts) + ')'

def formatSlopeTerm(slope, name, at):
    # " + 2(x - 1)": slope times (name - at), with its sign in front
    if slope >= 0:
        sign = ' + '
    else:
        sign = ' - '
    if at == 0:
        inside = name
    elif at > 0:
        inside = f'({name} - {formatShort(at)})'
    else:
        inside = f'({name} + {formatShort(-at)})'
    return sign + formatShort(abs(slope)) + inside

# ---------- 1. slopes and tangents ----------

def getSlope(tokens, x, y, variable):
    # The slope of f in the x (or y) direction at (x, y): the central
    # difference (f(a + h) - f(a - h)) / 2h with a tiny h. Its error
    # shrinks like h^2, so it is far more exact than (f(a + h) - f(a)) / h.
    # Returns None if f has no value there.
    h = SLOPE_STEP
    if variable == 'x':
        ahead = evaluate(tokens, x + h, y)
        behind = evaluate(tokens, x - h, y)
    else:
        ahead = evaluate(tokens, x, y + h)
        behind = evaluate(tokens, x, y - h)
    center = evaluate(tokens, x, y)
    if None in (ahead, behind, center):
        return None
    # At a corner the left and right slopes still disagree at half a step.
    gap = abs(ahead - 2 * center + behind)
    if gap > 1e-5 * h:
        dx, dy = (h / 2, 0) if variable == 'x' else (0, h / 2)
        plus = evaluate(tokens, x + dx, y + dy)
        minus = evaluate(tokens, x - dx, y - dy)
        if None in (plus, minus) or abs(plus - 2 * center + minus) > 0.4 * gap:
            return None
    return (ahead - behind) / (2 * h)

def getSecondSlope(tokens, x, y, first, second):
    # The slope of the slope: how the `first` slope changes in the
    # `second` direction (the same central difference, used twice)
    h = SLOPE_STEP
    if second == 'x':
        ahead = getSlope(tokens, x + h, y, first)
        behind = getSlope(tokens, x - h, y, first)
    else:
        ahead = getSlope(tokens, x, y + h, first)
        behind = getSlope(tokens, x, y - h, first)
    if ahead == None or behind == None:
        return None
    return (ahead - behind) / (2 * h)

# ---------- 2. area and Riemann sums ----------

def sampleInterval(tokens, a, b, n):
    # n + 1 evenly spaced points (x, f(x)) from a to b, or None if f has
    # no value at one of them
    points = []
    for k in range(n + 1):
        x = a + k * (b - a) / n
        value = evaluate(tokens, x, 0)
        if value == None:
            return None
        points.append((x, value))
    return points

def simpson(values, width):
    # Simpson's rule on evenly spaced values (an odd number of them,
    # `width` apart). It fits a parabola through each 3 neighbouring
    # values, which works out to: the two ends count once, the
    # odd-numbered points 4 times, the other inner points 2 times, and
    # the total is multiplied by width / 3.
    n = len(values) - 1
    total = 0
    for k in range(n + 1):
        if k == 0 or k == n:
            weight = 1
        elif k % 2 == 1:
            weight = 4
        else:
            weight = 2
        total += weight * values[k]
    return total * width / 3

def getExtent(values):
    # The biggest distance from 0 among the values
    biggest = 0
    for value in values:
        biggest = max(biggest, abs(value))
    return biggest

def getHeights(points):
    # [f(x0), f(x1), ...] from [(x0, f(x0)), (x1, f(x1)), ...]
    heights = []
    for (x, height) in points:
        heights.append(height)
    return heights

# ---------- 3. solids of revolution ----------

# ---------- 4. volume under a surface ----------

def getColumns(tokens, x0, x1, y0, y1, steps):
    # Splits the region into steps x steps little rectangles and finds f
    # at the middle of each. Returns a list of
    # (xLeft, xRight, yLeft, yRight, height), or None if f has no value
    # at one of the middles.
    width = (x1 - x0) / steps
    depth = (y1 - y0) / steps
    columns = []
    for i in range(steps):
        for j in range(steps):
            left = x0 + i * width
            front = y0 + j * depth
            height = evaluate(tokens, left + width / 2, front + depth / 2)
            if height == None:
                return None
            columns.append((left, left + width, front, front + depth, height))
    return columns

# ---------- 5. level curves and critical points ----------

def getValueRange(grid, viewRange):
    # The lowest and highest values in a sampled grid, kept inside the
    # box's -range to range; (None, None) if there are no values
    low = None
    high = None
    for column in grid:
        for value in column:
            if value != None:
                value = max(-viewRange, min(viewRange, value))
                if low == None or value < low:
                    low = value
                if high == None or value > high:
                    high = value
    return (low, high)

def findCriticalPoint(tokens, x, y):
    # Newton's method on the two slopes, starting at (x, y). Near a
    # critical point the slopes change almost like a plane, so solve
    #     fxx * dx + fxy * dy = -fx
    #     fxy * dx + fyy * dy = -fy
    # for the step (dx, dy) (Cramer's rule), move by it, and repeat.
    # Returns (x, y) where both slopes are about 0, or None.
    for step in range(NEWTON_STEPS):
        fx = getSlope(tokens, x, y, 'x')
        fy = getSlope(tokens, x, y, 'y')
        fxx = getSecondSlope(tokens, x, y, 'x', 'x')
        fxy = getSecondSlope(tokens, x, y, 'x', 'y')
        fyy = getSecondSlope(tokens, x, y, 'y', 'y')
        if None in [fx, fy, fxx, fxy, fyy]:
            return None
        det = fxx * fyy - fxy * fxy
        if abs(det) < 0.000000001:
            return None                  # flat: Newton can't choose a step
        dx = (-fx * fyy + fy * fxy) / det
        dy = (-fy * fxx + fx * fxy) / det
        x += dx
        y += dy
        if abs(dx) + abs(dy) < 0.000000001:
            break
    fx = getSlope(tokens, x, y, 'x')
    fy = getSlope(tokens, x, y, 'y')
    if fx == None or fy == None or abs(fx) + abs(fy) > 0.00001:
        return None                      # never settled on a critical point
    return (x, y)

def classifyCriticalPoint(tokens, x, y):
    # Second derivative test with D = fxx * fyy - fxy^2:
    #   D > 0 and fxx > 0 -> min,  D > 0 and fxx < 0 -> max,
    #   D < 0 -> saddle,  D about 0 -> the test can't tell
    fxx = getSecondSlope(tokens, x, y, 'x', 'x')
    fxy = getSecondSlope(tokens, x, y, 'x', 'y')
    fyy = getSecondSlope(tokens, x, y, 'y', 'y')
    if None in [fxx, fxy, fyy]:
        return 'unknown'
    d = fxx * fyy - fxy ** 2
    if abs(d) < 0.000001:
        return 'unknown'
    if d < 0:
        return 'saddle'
    if fxx > 0:
        return 'min'
    return 'max'

def getCriticalLines(points):
    # How many of each kind, then one line per critical point (the first
    # few), e.g. "min at (1, 0), z = -2"
    if points == []:
        return ['no critical points in view']
    counts = []
    for name in CRITICAL_KINDS:
        count = 0
        for point in points:
            if point[3] == name:
                count += 1
        if count > 0:
            counts.append(f'{count} {name}')
    lines = ['found ' + ', '.join(counts)]
    for (x, y, height, kind) in points[:MAX_RESULTS_SHOWN]:
        lines.append(f'{kind} at {formatVector((x, y))}, '
                     f'z = {formatShort(height)}')
    if len(points) > MAX_RESULTS_SHOWN:
        lines.append(f'and {len(points) - MAX_RESULTS_SHOWN} more '
                     '(marked on the graph)')
    return lines

# ---------- vectors and clipping ----------

def vectorLength(vector):
    total = 0
    for value in vector:
        total += value ** 2
    return math.sqrt(total)

def scaleToLength(vector, length):
    # The same direction as vector (or opposite, for a negative length)
    # with the given length; None for the zero vector
    size = vectorLength(vector)
    if size == 0:
        return None
    result = []
    for value in vector:
        result.append(value * length / size)
    return tuple(result)

def addVectors(u, v):
    result = []
    for k in range(len(u)):
        result.append(u[k] + v[k])
    return tuple(result)

def clipSegmentToBox(start, end, viewRange):
    # The part of a segment (2D or 3D) inside the box
    return clipSegment(start, end, [(-viewRange, viewRange)] * len(start))

def clipSegment(start, end, limits):
    # The part of a segment where each coordinate is between its limits
    # (low, high), as (newStart, newEnd), or None.
    # Algorithm: points on the segment are start + t * (end - start) for
    # t from 0 to 1. Each pair of walls allows only some t; keep the t
    # allowed by every pair.
    tLow, tHigh = 0, 1
    for axis in range(len(start)):
        low, high = limits[axis]
        change = end[axis] - start[axis]
        if change == 0:
            if not low <= start[axis] <= high:
                return None              # parallel to the walls, outside
        else:
            t1 = (low - start[axis]) / change
            t2 = (high - start[axis]) / change
            tLow = max(tLow, min(t1, t2))
            tHigh = min(tHigh, max(t1, t2))
    if tLow > tHigh:
        return None
    return (pointBetween(start, end, tLow), pointBetween(start, end, tHigh))
