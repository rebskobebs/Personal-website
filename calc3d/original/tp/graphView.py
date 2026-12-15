# graphView.py
# 3D Graphing Calculator (15-112 TP3): the view.
#   - where everything is on the screen (the same rectangles are used for
#     drawing and for clicks)
#   - drawing the graph panel (2D and 3D) and the input panel
# Nothing here changes app. Uses graphMath.py and graphTools.py.

from cmu_graphics import *
import math
from graphMath import *
from graphTools import *

#############################################################
# Layout helpers: each returns a rectangle (left, top, width, height)
# The same rectangle is used to draw a control and to check clicks on it.
#############################################################

def pointInRect(x, y, rect):
    left, top, width, height = rect
    return left <= x <= left + width and top <= y <= top + height

def getButtonAt(x, y):
    # The name of the button under (x, y), or None
    for name in BUTTONS:
        if pointInRect(x, y, BUTTONS[name]):
            return name
    return None

def getGraphViewportRect():
    # Where a drag may start: the left panel below the button row
    return (0, GRAPH_AREA_TOP, GRAPH_WIDTH, WINDOW_HEIGHT - GRAPH_AREA_TOP)

def getRowRect(app, index):
    # Walk down from the first visible row; each line shown under a row
    # (an error, a note, or a tool's results) takes an extra
    # MESSAGE_HEIGHT, which pushes later rows down.
    top = ROWS_TOP
    for i in range(app.firstVisibleRow, index):
        top += ROW_HEIGHT + ROW_GAP + getMessageHeight(app, i)
    return (CONTENT_LEFT, top, CONTENT_WIDTH, ROW_HEIGHT)

def getMessageHeight(app, index):
    # The space taken by the lines under a row
    height = len(getRowMessages(app, index)) * MESSAGE_HEIGHT
    if app.rows[index].slider != None:
        height += SLIDER_HEIGHT
    return height

def getSliderRect(app, index):
    # The line a slider's knob moves along, just under its row
    left, top, width, height = getRowRect(app, index)
    return (left + TEXT_OFFSET, top + height, SLIDER_TRACK, SLIDER_HEIGHT)

def getSliderAt(app, x, y):
    # The index of the row whose slider is under (x, y), or None
    for i in range(len(app.rows)):
        if app.rows[i].slider != None and rowFits(app, i):
            left, top, width, height = getSliderRect(app, i)
            if pointInRect(x, y, (left - 10, top, width + 20, height)):
                return i
    return None

def getToggleRect(app, index):
    left, top, width, height = getRowRect(app, index)
    return (left + TOGGLE_LEFT, top + TOGGLE_TOP, TOGGLE_WIDTH, TOGGLE_HEIGHT)

def getRemoveRect(app, index):
    left, top, width, height = getRowRect(app, index)
    removeLeft = left + width - REMOVE_PADDING - REMOVE_SIZE
    removeTop = top + REMOVE_PADDING
    return (removeLeft, removeTop, REMOVE_SIZE, REMOVE_SIZE)

def getToggleHitRect(app, index):
    # The whole strip left of the text (switch plus its on/off caption)
    left, top, width, height = getRowRect(app, index)
    return (left, top, TEXT_OFFSET - 4, height)

def rowFits(app, index):
    # A row is on screen if it is not scrolled off the top and it (plus
    # the lines under it) ends above the keypad
    if index < app.firstVisibleRow:
        return False
    left, top, width, height = getRowRect(app, index)
    bottom = top + height + getMessageHeight(app, index)
    return bottom <= ROWS_BOTTOM

def getRowsAreaRect():
    # Where the expression rows are shown, between the buttons and keypad
    return (CONTENT_LEFT, ROWS_TOP, CONTENT_WIDTH, ROWS_BOTTOM - ROWS_TOP)

def getRowAt(app, x, y):
    # The index of the drawn row under (x, y), or None
    for i in range(len(app.rows)):
        if rowFits(app, i) and pointInRect(x, y, getRowRect(app, i)):
            return i
    return None

def getKeySpan(labels, row, col):
    # A key covers its own cell plus any None cells to its right
    span = 1
    while col + span < len(labels[row]) and labels[row][col + span] == None:
        span += 1
    return span

def getKeyRect(row, col):
    # Main keypad: a table with no gaps between keys
    columnWidth = CONTENT_WIDTH / KEY_COLUMNS
    left = CONTENT_LEFT + col * columnWidth
    top = KEYPAD_TOP + row * KEY_HEIGHT
    width = getKeySpan(KEY_LABELS, row, col) * columnWidth
    return (left, top, width, KEY_HEIGHT)

def getLabelAt(labels, getRect, x, y):
    # The label of the key under (x, y) in a keypad, or None.
    # getRect(row, col) is that keypad's rectangle function.
    for row in range(len(labels)):
        for col in range(len(labels[row])):
            label = labels[row][col]
            if label != None and pointInRect(x, y, getRect(row, col)):
                return label
    return None

def getCalcKeyRect(row, col):
    # Calculator keypad: separate keys with a gap between them
    gapsInRow = (CALC_KEY_COLUMNS - 1) * CALC_KEY_GAP
    columnWidth = (CONTENT_WIDTH - gapsInRow) / CALC_KEY_COLUMNS
    span = getKeySpan(CALC_KEY_LABELS, row, col)
    left = CONTENT_LEFT + col * (columnWidth + CALC_KEY_GAP)
    top = CALC_KEYPAD_TOP + row * (CALC_KEY_HEIGHT + CALC_KEY_GAP)
    width = span * columnWidth + (span - 1) * CALC_KEY_GAP
    return (left, top, width, CALC_KEY_HEIGHT)

def getCalcDisplayRect():
    return (CONTENT_LEFT, CALC_DISPLAY_TOP, CONTENT_WIDTH, CALC_DISPLAY_HEIGHT)

def getMenuRect():
    # Menus open exactly over the keypad
    return (CONTENT_LEFT, KEYPAD_TOP, CONTENT_WIDTH, KEYPAD_HEIGHT)

def getMenuCloseRect():
    left = CONTENT_RIGHT - 8 - MENU_CLOSE_SIZE
    return (left, KEYPAD_TOP + 7, MENU_CLOSE_SIZE, MENU_CLOSE_SIZE)

def getMenuCellRect(columns, cellHeight, index):
    # Menu items are laid out left to right, then top to bottom
    row = index // columns
    col = index % columns
    cellWidth = CONTENT_WIDTH / columns
    left = CONTENT_LEFT + col * cellWidth
    top = KEYPAD_TOP + MENU_TITLE_HEIGHT + row * cellHeight
    return (left, top, cellWidth, cellHeight)

#############################################################
# View: top level
#############################################################

def redrawAll(app):
    drawGraphPanel(app)
    drawInputPanel(app)
    drawButtons(app)         # last, so a graph never covers them

#############################################################
# View: shared helpers
#############################################################

def drawRoundedRect(left, top, width, height, radius, fill):
    # cmu_graphics has no rounded rectangles, so build one from
    # two overlapping rectangles and four corner circles.
    # Skip a rectangle whose size would be 0 (e.g. a pill shape where
    # radius is exactly half the height); cmu_graphics rejects size 0.
    if width - 2 * radius > 0:
        drawRect(left + radius, top, width - 2 * radius, height, fill=fill)
    if height - 2 * radius > 0:
        drawRect(left, top + radius, width, height - 2 * radius, fill=fill)
    for cx in [left + radius, left + width - radius]:
        for cy in [top + radius, top + height - radius]:
            drawCircle(cx, cy, radius, fill=fill)

def drawRoundedBox(rect, radius, fill, border, borderWidth=1):
    # A rounded rectangle with a border: draw the border color, then
    # the fill color inset by the border width.
    left, top, width, height = rect
    drawRoundedRect(left, top, width, height, radius, border)
    drawRoundedRect(left + borderWidth, top + borderWidth,
                    width - 2 * borderWidth, height - 2 * borderWidth,
                    radius - borderWidth, fill)

def drawRoundedButton(rect, label, fill=BUTTON_FILL, textColor='black',
                      size=16):
    # The boxed style used by Reset, 2D/3D, zoom, Undo, Redo, Shapes, ...
    left, top, width, height = rect
    drawRoundedBox(rect, BUTTON_CORNER, fill, 'black')
    drawLabel(label, left + width / 2, top + height / 2, size=size,
              fill=textColor)

def drawButton(rect, label, fill=BUTTON_FILL, border=BORDER,
               textColor='black', size=16):
    left, top, width, height = rect
    drawRect(left, top, width, height, fill=fill, border=border)
    drawLabel(label, left + width / 2, top + height / 2,
              size=size, fill=textColor)

def getKeyFontSize(label):
    if label == 'other functions':
        return 14
    if label in SMALL_GLYPH_KEYS:
        return 26
    return 16

def textWithCursor(text, cursor):
    # "x^2" with the cursor at 2 -> "x^|2"
    return text[:cursor] + '|' + text[cursor:]

#############################################################
# View: graph panel (left)
#############################################################

def drawGraphPanel(app):
    drawRect(0, 0, GRAPH_WIDTH, WINDOW_HEIGHT, fill=GRAPH_BG)
    if app.viewMode == '3D':
        draw3DView(app)
    else:
        draw2DView(app)

def getPointLabel(point):
    # "(1, 2, 3)" for a 3D point, "(1, 2)" for a 2D point
    parts = []
    for value in point:
        parts.append(str(value))
    return '(' + ', '.join(parts) + ')'

# ---------- 3D ----------

def draw3DView(app):
    drawCube(app)
    drawGrid(app)
    drawAxes(app)
    drawSurfaces(app)
    drawLevelCurves(app)     # on top, so the contour map is always readable
    drawAxisNumbers(app)     # after surfaces, so the numbers stay readable
    drawPoints(app)
    drawTools(app)

def drawCube(app):
    # Project each corner once, then connect the 12 edges
    screenCorners = []
    for corner in app.cubeCorners:
        screenCorners.append(projectPoint(app, corner))
    for (i, j) in app.cubeEdges:
        x0, y0 = screenCorners[i]
        x1, y1 = screenCorners[j]
        drawLine(x0, y0, x1, y1, fill=CUBE_COLOR)

def drawGrid(app):
    # Light lines between the numbers, then darker lines at the numbers,
    # in both directions (like Desmos). 0 is skipped: the axes are there.
    r = getViewRange(app)
    for (values, color) in [(getMinorValues(app), FLOOR_GRID_COLOR),
                            (getTickValues(app), MAJOR_GRID_COLOR)]:
        for value in values:
            drawGraphLine(app, flat(app, value, -r), flat(app, value, r),
                          color)
            drawGraphLine(app, flat(app, -r, value), flat(app, r, value),
                          color)

def drawAxisNumbers(app):
    # Gray numbers with a small tick mark along each axis, like Desmos.
    # The x and y numbers are a short way from their axis (placed in graph
    # coordinates, so they turn with the graph); the z numbers sit just
    # left of the z axis.
    r = getViewRange(app)
    if app.viewMode == '3D':
        tick, away = r * 0.03, r * NUMBER_OFFSET
    else:
        tick, away = r * 0.02, r * NUMBER_OFFSET * 0.5
    origin = project(app, flat(app, 0, 0))
    for value in getTickValues(app):
        label = formatNumber(value)
        drawGraphLine(app, flat(app, value, -tick), flat(app, value, tick),
                      TICK_COLOR)
        drawTickLabel(label, project(app, flat(app, value, -away)),
                      project(app, flat(app, value, 0)), origin)
        drawGraphLine(app, flat(app, -tick, value), flat(app, tick, value),
                      TICK_COLOR)
        drawTickLabel(label, project(app, flat(app, -away, value)),
                      project(app, flat(app, 0, value)), origin)
        if app.viewMode == '3D':
            drawGraphLine(app, (-tick, 0, value), (tick, 0, value),
                          TICK_COLOR)
            x, y = project(app, (0, 0, value))
            drawTickLabel(label, (x - 16, y), (x, y), origin)

def drawPoints(app):
    # Points inside the box are drawn; points outside wait for zoom out.
    # In 2D a point uses only its x and y.
    for row in app.rows:
        if row.point != None and row.visible:
            point = row.point
            if app.viewMode == '2D':
                point = (point[0], point[1])
            if isInsideBox(app, point):
                screenX, screenY = project(app, point)
                drawPointWithLabel(screenX, screenY, getPointLabel(point),
                                   row.color)

def drawTickLabel(label, labelPoint, axisPoint, origin):
    # One axis number at labelPoint. Numbers whose spot on the axis is too
    # close to where the axes cross are skipped (the axes crowd there).
    if math.dist(axisPoint, origin) < TICK_ORIGIN_GAP:
        return
    x, y = labelPoint
    drawLabel(label, x, y, size=TICK_FONT_SIZE, fill=TICK_COLOR)

def drawAxes(app):
    names = ['X', 'Y', 'Z']
    colors = [X_AXIS_COLOR, Y_AXIS_COLOR, Z_AXIS_COLOR]
    for axis in range(3):
        # Build the axis endpoints by setting one coordinate at a time
        negativeEnd = [0, 0, 0]
        positiveEnd = [0, 0, 0]
        labelSpot = [0, 0, 0]
        negativeEnd[axis] = -AXIS_LENGTH
        positiveEnd[axis] = AXIS_LENGTH
        labelSpot[axis] = AXIS_LABEL_DISTANCE
        x0, y0 = projectPoint(app, tuple(negativeEnd))
        x1, y1 = projectPoint(app, tuple(positiveEnd))
        labelX, labelY = projectPoint(app, tuple(labelSpot))
        drawLine(x0, y0, x1, y1, fill=colors[axis], lineWidth=2)
        drawLabel(names[axis], labelX, labelY, size=16, bold=True,
                  fill=colors[axis])

def drawSurfaces(app):
    # Every surface is made of little flat pieces. Pieces from ALL
    # surfaces are drawn together from the farthest to the nearest
    # ("painter's algorithm"), so nearer pieces cover the ones behind.
    # The 3D tools' shapes (tangent planes, solids, columns, polar and
    # parametric surfaces) are made of flat pieces too, and are sorted
    # with the rest.
    pieces = []
    for row in app.rows:
        if row.visible:
            pieces += getRowPieces(app, row)
    pieces += getToolPieces(app)
    pieces.sort(key=getPieceDepth, reverse=True)     # farthest first
    for (depth, shade, screenPoints, opacity, border) in pieces:
        drawFilledPolygon(screenPoints, shade, opacity, border)

def getPieceDepth(piece):
    return piece[0]

def getRowGrid(app, row):
    # The grid of heights of a visible z = f(x, y) row, or None. All of
    # them use the same x, y grid points, so two grids can be compared
    # square by square.
    equation = getRowEquation(app, row)
    if row.visible and equation != None:
        plan = getDrawPlan(app, equation)
        if plan != None and plan[0] == 'surface':
            sample = app.samples.get(getSampleKey(app, *plan), None)
            if sample != None:
                return sample['grid']
    return None

def getRowPieces(app, row):
    # The shaded pieces for one row's equation (worked out by updateSamples)
    equation = getRowEquation(app, row)
    plan = None
    if equation != None:
        plan = getDrawPlan(app, equation)
    if plan == None:
        return []
    kind, side = plan
    opacity = SURFACE_OPACITY
    if row.tool != None:                 # some tools draw it see-through
        opacity = row.tool.equationOpacity
    steps = None
    if kind == 'implicit':               # a coarser grid while dragging
        steps = IMPLICIT_DRAG_STEPS if app.isDragging else IMPLICIT_STEPS
    sample = app.samples.get(getSampleKey(app, kind, side, steps), None)
    if sample == None:
        return []
    polygons = sample
    if kind == 'surface':
        otherGrids = []
        for other in app.rows:
            grid = getRowGrid(app, other)
            if other is not row and grid != None:
                otherGrids.append(grid)
        polygons = getSurfacePolygons(app, sample, otherGrids)
    pieces = []
    for polygon in polygons:
        addShadedPolygon(app, pieces, polygon, row.color, opacity)
    return pieces

def getSurfacePolygons(app, sample, otherGrids):
    # A surface's flat pieces: one per grid square (every 2nd one while
    # dragging), plus the rim pieces.
    # Squares where another surface crosses this one are cut along the
    # crossing first, so the two surfaces meet in a smooth line.
    grid = sample['grid']
    viewRange = getViewRange(app)
    step = 2 * viewRange / SURFACE_STEPS
    s = DRAG_SURFACE_STRIDE if app.isDragging else 1
    result = []
    for i in range(0, SURFACE_STEPS, s):
        for j in range(0, SURFACE_STEPS, s):
            x = -viewRange + i * step
            y = -viewRange + j * step
            corners = [(x, y, grid[i][j]),
                       (x + s * step, y, grid[i + s][j]),
                       (x + s * step, y + s * step, grid[i + s][j + s]),
                       (x, y + s * step, grid[i][j + s])]
            polygons = [corners]
            for other in otherGrids:
                otherHeights = [other[i][j], other[i + s][j],
                                other[i + s][j + s], other[i][j + s]]
                polygons = splitWhereSurfacesCross(polygons, corners,
                                                   otherHeights, x, y, s * step)
            result += polygons
    if s == 1:                           # rims only with the full grid
        result += sample['rim']
    return result

def splitWhereSurfacesCross(polygons, corners, otherHeights, x0, y0, size):
    # Painter's algorithm draws a whole piece in front of or behind another
    # surface. A square that the other surface crosses is half in front
    # and half behind, which looks like stairs. So cut it along the
    # crossing. Algorithm:
    #   1. at each corner, difference = this height - the other height,
    #   2. no sign change: the surfaces don't cross here, keep it whole,
    #   3. otherwise cut each piece where the difference is 0 (estimating
    #      it inside the square from the 4 corners), into the part below
    #      the other surface and the part above it.
    differences = []
    for k in range(4):
        if corners[k][2] == None or otherHeights[k] == None:
            return polygons
        differences.append(corners[k][2] - otherHeights[k])
    if min(differences) >= 0 or max(differences) <= 0:
        return polygons
    result = []
    for polygon in polygons:
        withDifference = []
        for (x, y, z) in polygon:
            d = getDifferenceAt(differences, x, y, x0, y0, size)
            withDifference.append((x, y, z, d))
        for keepBelow in [True, False]:
            # coordinate 3 is the difference: keep d <= 0, then d >= 0
            half = clipPolygonSide(withDifference, 3, 0, keepBelow)
            if len(half) >= 3:
                withoutDifference = []
                for point in half:
                    withoutDifference.append((point[0], point[1], point[2]))
                result.append(withoutDifference)
    return result

def getDifferenceAt(differences, x, y, x0, y0, size):
    # Estimates the difference at (x, y) inside the square from its 4
    # corners (bilinear interpolation): mix the corners by how close
    # (x, y) is to each one. u and v go from 0 to 1 across the square.
    d00, d10, d11, d01 = differences
    u = (x - x0) / size
    v = (y - y0) / size
    return (d00 * (1 - u) * (1 - v) + d10 * u * (1 - v) +
            d11 * u * v + d01 * (1 - u) * v)

def addShadedPolygon(app, pieces, polygon, colorName,
                     opacity=SURFACE_OPACITY, border=None):
    # Adds (depth, shade, screenPoints, opacity, border) for one piece, if
    # it can be drawn: every corner needs a value, it must not jump across
    # the box, and it is cut to the inside of the box (in z, and also in x
    # and y for tool shapes like solids of revolution). depth is how far
    # its center is into the screen (painter's algorithm sorts by it).
    viewRange = getViewRange(app)
    heights = []
    for point in polygon:
        if point[2] == None:
            return                       # no value at a corner: skip
        heights.append(point[2])
    if len(polygon) < 3 or jumpsAcrossBox(heights, viewRange):
        return
    clipped = polygon
    for axis in range(3):
        clipped = clipPolygonToRange(clipped, axis, viewRange)
        if len(clipped) < 3:
            return                       # entirely outside the box
    limits = getXLimits(app)             # an x slider cuts it further
    if limits != None:
        clipped = clipPolygonSide(clipped, 0, limits[1], True)
        clipped = clipPolygonSide(clipped, 0, limits[0], False)
        if len(clipped) < 3:
            return
    screenPoints = []
    for point in clipped:
        screenPoints.append(project(app, point))
    shade = getShade(colorName, getBrightness(app, polygon))
    pieces.append((getDepth(app, getCenter(clipped)), shade, screenPoints,
                   opacity, border))

def getDepth(app, point):
    # How far into the screen a graph point is (bigger = farther)
    return getViewCoordinates(app, toCubeUnits(app, point))[2]

def getBrightness(app, polygon):
    # How directly a piece faces the light, from DARKEST_SHADE to 1.
    # Algorithm: the piece's normal (the direction straight out of it) is
    # a cross product of two directions lying in it (for a 4-sided piece,
    # its two diagonals). Rotate it into view coordinates; the dot product
    # with the light direction measures how much it faces the light. Both
    # sides of a surface are lit, so we use the absolute value.
    p = []
    for point in polygon:
        p.append(toCubeUnits(app, point))
    if len(p) == 4:
        direction1 = subtract(p[2], p[0])
        direction2 = subtract(p[3], p[1])
    else:
        direction1 = subtract(p[1], p[0])
        direction2 = subtract(p[2], p[0])
    normal = crossProduct(direction1, direction2)
    length = math.sqrt(dotProduct(normal, normal))
    if length == 0:
        return 1
    viewNormal = getViewCoordinates(app, normal)
    facing = abs(dotProduct(viewNormal, LIGHT_DIRECTION)) / length
    return DARKEST_SHADE + (1 - DARKEST_SHADE) * facing

def drawFilledPolygon(screenPoints, shade, opacity, border):
    coordinates = []
    for (x, y) in screenPoints:
        coordinates.append(x)
        coordinates.append(y)
    red, green, blue = shade
    drawPolygon(*coordinates, fill=rgb(red, green, blue), opacity=opacity,
                border=border, borderWidth=0.5)

# ---------- tools in 3D ----------

def getVisibleTools(app):
    # [(tool, color)] for every visible tool
    result = []
    for row in app.rows:
        if row.visible and row.tool != None:
            result.append((row.tool, row.color))
    return result

def getToolPieces(app):
    # Shaded pieces for every visible tool, ready to be sorted with the
    # surfaces (see drawSurfaces)
    pieces = []
    for (tool, color) in getVisibleTools(app):
        for polygon in tool.getPolygons(app):
            addShadedPolygon(app, pieces, polygon, tool.getPolygonColor(color),
                             SURFACE_OPACITY, tool.border)
    return pieces

def drawLevelCurves(app):
    # Drawn after the surfaces, so the map on the floor is never hidden
    for (tool, color) in getVisibleTools(app):
        if isinstance(tool, LevelCurves):
            tool.drawLevels(app, color)

def drawTools(app):
    # Points, arrows and lines drawn on top of the surfaces (3D) or under
    # the curves (2D)
    for (tool, color) in getVisibleTools(app):
        if app.viewMode == '3D':
            tool.draw3D(app, color)
        else:
            tool.draw2D(app, color)

# ---------- 2D ----------

def draw2DView(app):
    drawGrid(app)
    draw2DBox(app)
    draw2DAxes(app)
    drawAxisNumbers(app)
    drawTools(app)           # before the curves, so shading is under them
    drawCurves(app)
    drawPoints(app)

def draw2DBox(app):
    # The edge of the visible square (it spins with the graph)
    r = getViewRange(app)
    corners = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for k in range(4):
        drawGraphLine(app, corners[k], corners[(k + 1) % 4], BOX_2D_COLOR, 2)

def draw2DAxes(app):
    # x axis left to right, y axis bottom to top, arrows at the + ends
    r = getViewRange(app)
    labelDistance = r * 1.08
    draw2DAxis(app, (-r, 0), (r, 0), (labelDistance, 0), 'X', X_AXIS_COLOR)
    draw2DAxis(app, (0, -r), (0, r), (0, labelDistance), 'Y', Y_AXIS_COLOR)

def draw2DAxis(app, start, end, labelSpot, name, color):
    x0, y0 = project2D(app, start[0], start[1])
    x1, y1 = project2D(app, end[0], end[1])
    labelX, labelY = project2D(app, labelSpot[0], labelSpot[1])
    drawLine(x0, y0, x1, y1, fill=color, lineWidth=2, arrowEnd=True)
    drawLabel(name, labelX, labelY, size=16, bold=True, fill=color)

def drawCurves(app):
    # Each visible equation row is drawn as a curve in its own color
    for row in app.rows:
        equation = getRowEquation(app, row)
        if row.visible and equation != None:
            side = getFlatFunction(equation)
            if side != None:
                key = getSampleKey(app, 'curve', side)
                if key in app.samples:   # filled in by updateSamples
                    drawCurve(app, app.samples[key], row.color)
                    drawSliderPoint(app, side, row.color)

def drawCurve(app, pieces, color):
    # The curve is a list of short pieces found by sampleFlatCurve
    for (start, end) in pieces:
        piece = clipToXLimits(app, start, end)
        if piece != None:
            drawGraphLine(app, piece[0], piece[1], color, 2)

def clipToXLimits(app, start, end):
    # The part of a 2D piece that an x slider shows, or None
    limits = getXLimits(app)
    if limits == None:
        return (start, end)
    viewRange = getViewRange(app)
    return clipSegment(start, end, [limits, (-viewRange, viewRange)])

def drawSliderPoint(app, side, color):
    # A dot where a curve y = f(x) meets an x slider's knob
    limits = getXLimits(app)
    if limits == None:
        return
    x = limits[1]
    height = getCurveHeight(side, x)
    if height != None and isInsideBox(app, (x, height)):
        screenX, screenY = project2D(app, x, height)
        drawPointWithLabel(screenX, screenY, formatVector((x, height)), color)

def getCurveHeight(side, x):
    # The tokens stand for y - f(x) = 0 or f(x) - y = 0 (see
    # getFlatFunction), so if y only appears as plain +-y, then its value
    # at y = 0 and the slope in y give the height. None for other curves.
    atZero = evaluate(side, x, 0)
    atOne = evaluate(side, x, 1)
    atTwo = evaluate(side, x, 2)
    if atZero == None or atOne == None or atTwo == None:
        return None
    slope = atOne - atZero
    isStraight = abs((atTwo - atOne) - slope) < 0.000001
    if abs(slope) < 0.000001 or not isStraight:
        return None
    return -atZero / slope

#############################################################
# View: input panel (right)
#############################################################

def drawInputPanel(app):
    drawRect(PANEL_LEFT, 0, PANEL_WIDTH, WINDOW_HEIGHT, fill=PANEL_BG)
    drawLine(PANEL_LEFT, 0, PANEL_LEFT, WINDOW_HEIGHT, fill=BORDER)
    if app.calcMode:
        drawCalculatorDisplay(app)
        drawKeypad(CALC_KEY_LABELS, getCalcKeyRect, drawRoundedButton)
    else:
        for i in range(len(app.rows)):
            if rowFits(app, i):
                drawExpressionRow(app, i)
        if app.openMenu != None:
            drawMenu(app, app.openMenu)
        else:
            drawKeypad(KEY_LABELS, getKeyRect, drawButton)

def drawButtons(app):
    # Selected buttons (current mode, calculator on) are filled blue
    for name in BUTTONS:
        size = 20 if name in {'-', '+'} else 16
        if name == app.viewMode or (name == 'Calculator' and app.calcMode):
            drawRoundedButton(BUTTONS[name], name, fill=ENTER_FILL,
                              textColor='white')
        else:
            drawRoundedButton(BUTTONS[name], name, size=size)
    viewRange = getViewRange(app)
    drawLabel(f'Range: -{viewRange} to {viewRange}', ZOOM_OUT_LEFT - 10,
              RESET_TOP + RESET_HEIGHT / 2, size=13, align='right',
              fill='dimGray')

def drawKeypad(labels, getRect, drawOneKey):
    # drawOneKey is drawButton (rows) or drawRoundedButton (calculator)
    for row in range(len(labels)):
        for col in range(len(labels[row])):
            label = labels[row][col]
            if label == 'Enter':
                drawOneKey(getRect(row, col), label, fill=ENTER_FILL,
                           textColor='white')
            elif label != None:
                drawOneKey(getRect(row, col), label, fill=KEY_FILL,
                           size=getKeyFontSize(label))

def drawMenu(app, title):
    # White panel with a title, a close button, and a cell for each item
    items, columns, cellHeight, nameSize, textSize = MENUS[title]
    left, top, width, height = getMenuRect()
    drawRect(left, top, width, height, fill='white', border=BORDER)
    drawLabel(title, left + 14, top + MENU_TITLE_HEIGHT / 2, size=18,
              bold=True, align='left')
    drawButton(getMenuCloseRect(), '×', fill=None, border=None,
               textColor='dimGray', size=20)
    for i in range(len(items)):
        rect = getMenuCellRect(columns, cellHeight, i)
        if textSize == None:             # only a name
            drawButton(rect, items[i], fill='white')
        else:
            item = items[i]
            if title == 'Tools':
                command, source = toolCommand(app, item)
                label = 'Example' if source is None else f'Row {source + 1}'
                preview = command if len(command) <= 36 else command[:33] + '...'
                item = (item[0] + ' · ' + label, preview)
            drawMenuItem(rect, item, nameSize, textSize)

def drawMenuItem(rect, item, nameSize, textSize):
    # The name in bold, and the text a click puts in the row
    left, top, width, height = rect
    cx, cy = left + width / 2, top + height / 2
    drawRect(left, top, width, height, fill='white', border=BORDER)
    drawLabel(item[0], cx, cy - 8, size=nameSize, bold=True)
    drawLabel(item[1], cx, cy + 10, size=textSize, fill='dimGray')

def drawExpressionRow(app, index):
    text = app.rows[index].text
    left, top, width, height = getRowRect(app, index)
    isEditing = (index == app.activeRow)
    if isEditing:
        drawRoundedBox(getRowRect(app, index), ROW_CORNER, 'white',
                       SELECTED_BORDER, 2)
    else:
        drawRoundedBox(getRowRect(app, index), ROW_CORNER, 'white',
                       BORDER, 1)
    drawVisibilityToggle(app, index)
    drawRowText(app, text, isEditing, left + TEXT_OFFSET, top + height / 2)
    drawRemoveButton(app, index)
    drawRowMessages(app, index)
    if app.rows[index].slider != None:
        drawSlider(app, index)

def drawRowText(app, text, isEditing, left, cy):
    # While editing, a '|' at the cursor position shows where typing goes.
    # Long rows (tools) use a smaller font so they fit before the ×.
    size = 16
    if len(text) > LONG_ROW_CHARS:
        size = 13
    if len(text) > VERY_LONG_ROW_CHARS:
        size = 11
    if isEditing:
        drawLabel(textWithCursor(text, app.cursor), left, cy, size=size,
                  align='left')
    elif text == '':
        drawLabel(PLACEHOLDER, left, cy, size=16, align='left',
                  fill=PLACEHOLDER_TEXT)
    else:
        drawLabel(text, left, cy, size=size, align='left')

def drawSlider(app, index):
    # A line with its two ends, the knob, and the knob's value
    left, top, width, height = getSliderRect(app, index)
    row = app.rows[index]
    slider = row.slider
    low, high = slider.low, slider.high
    fraction = slider.getFraction()
    cy = top + 10
    knobX = left + fraction * width
    drawLine(left, cy, left + width, cy, fill='lightGray', lineWidth=4)
    drawLine(left, cy, knobX + 0.01, cy, fill=row.color, lineWidth=4)
    drawCircle(knobX, cy, 8, fill=row.color, border='white', borderWidth=2)
    drawLabel(formatShort(low), left, cy + 14, size=10, fill='dimGray')
    drawLabel(formatShort(high), left + width, cy + 14, size=10,
              fill='dimGray')
    drawLabel(f'{slider.name} = {formatShort(slider.value)}',
              left + width + 22, cy, size=14, align='left', bold=True)

def drawRowMessages(app, index):
    # Each line under the row, one below the other
    left, top, width, height = getRowRect(app, index)
    messages = getRowMessages(app, index)
    for k in range(len(messages)):
        text, color = messages[k]
        cy = top + height + k * MESSAGE_HEIGHT + MESSAGE_HEIGHT / 2
        if app.rows[index].slider != None:
            cy += SLIDER_HEIGHT
        drawLabel(text, left + TEXT_OFFSET, cy, size=12, align='left',
                  fill=color)

def drawVisibilityToggle(app, index):
    # A slide switch: knob on the right and colored track when on,
    # knob on the left and gray track when off. Caption underneath.
    isVisible = app.rows[index].visible
    color = app.rows[index].color
    left, top, width, height = getToggleRect(app, index)
    radius = height / 2
    if isVisible:
        trackFill, knobX, caption = color, left + width - radius, 'on'
    else:
        trackFill, knobX, caption = TOGGLE_OFF_FILL, left + radius, 'off'
    drawRoundedRect(left, top, width, height, radius, trackFill)
    drawCircle(knobX, top + radius, radius - 3, fill='white')
    rowTop = getRowRect(app, index)[1]
    drawLabel(caption, left + width / 2, rowTop + TOGGLE_LABEL_Y,
              size=10, fill='dimGray')

def drawRemoveButton(app, index):
    drawButton(getRemoveRect(app, index), '×', fill=None, border=None,
               textColor='dimGray', size=16)

# ---------- menus over the keypad ----------

# ---------- calculator mode ----------

def drawCalculatorDisplay(app):
    # History entries stacked upward from the input line, newest at the
    # bottom (like a paper tape). Only as many as fit are shown.
    left, top, width, height = getCalcDisplayRect()
    drawRoundedBox(getCalcDisplayRect(), ROW_CORNER, 'white', BORDER, 1)
    inputTop = top + height - CALC_INPUT_HEIGHT
    drawLine(left + 10, inputTop, left + width - 10, inputTop, fill=BORDER)
    drawCalculatorInput(app, left + 14, inputTop + CALC_INPUT_HEIGHT / 2)
    entriesThatFit = (height - CALC_INPUT_HEIGHT - 8) // CALC_ENTRY_HEIGHT
    entryBottom = inputTop - 4
    count = 0
    index = len(app.calcHistory) - 1
    while index >= 0 and count < entriesThatFit:
        entryTop = entryBottom - CALC_ENTRY_HEIGHT
        drawCalcHistoryEntry(app.calcHistory[index], left, entryTop, width)
        entryBottom = entryTop
        index -= 1
        count += 1

def drawCalculatorInput(app, left, cy):
    if app.calcInput == '' and app.calcHistory == []:
        drawLabel('|' + CALC_PLACEHOLDER, left, cy, size=18, align='left',
                  fill=PLACEHOLDER_TEXT)
    else:
        drawLabel(textWithCursor(app.calcInput, app.calcCursor), left, cy,
                  size=18, align='left')

def drawCalcHistoryEntry(entry, left, top, width):
    # Expression on the left, result right-aligned on the line below
    expression, resultText, isError = entry
    drawLabel(expression, left + 14, top + 13, size=15, align='left',
              fill='dimGray')
    resultColor = 'red' if isError else 'black'
    resultSize = 13 if isError else 18
    drawLabel(resultText, left + width - 14, top + 33, size=resultSize,
              align='right', fill=resultColor, bold=not isError)
