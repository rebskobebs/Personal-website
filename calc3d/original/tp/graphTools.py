# graphTools.py
# 3D Graphing Calculator (15-112 TP3): rows and tools.
#   - the classes Row and Slider
#   - reading a row's text into a point, equation, slider or tool
#   - the class Tool and its child classes, one for each tool
#   - the samples that rows need to be drawn (updateSamples)
# Uses graphMath.py.

from cmu_graphics import *
import math
from graphMath import *

#############################################################
# Drawing helpers the tools use
#############################################################

def drawLabelWithBackground(text, left, cy, size, color):
    # A left-aligned label on a mostly opaque white box, so axis and cube
    # lines behind it don't cut through the text. cmu_graphics can't
    # measure text, so the width is estimated at ~0.55 of the font size
    # per character, plus a little padding.
    padding = 3
    width = len(text) * size * 0.55 + 2 * padding
    height = size + 2 * padding
    drawRect(left - padding, cy - height / 2, width, height,
             fill='white', opacity=85)
    drawLabel(text, left, cy, size=size, align='left', fill=color)

def drawGraphLine(app, start, end, color, lineWidth=1):
    # A line between two points in graph coordinates, in either view
    x0, y0 = project(app, start)
    x1, y1 = project(app, end)
    drawLine(x0, y0, x1, y1, fill=color, lineWidth=lineWidth)

def drawPointWithLabel(screenX, screenY, label, color):
    drawCircle(screenX, screenY, POINT_RADIUS, fill=color)
    drawLabelWithBackground(label, screenX + 8, screenY - 10, 12, color)

def drawArrow(app, start, end, color, label):
    # An arrow between two graph points, cut to the box, with a label at
    # its tip
    segment = clipSegmentToBox(start, end, getViewRange(app))
    if segment == None:
        return
    x0, y0 = project(app, segment[0])
    x1, y1 = project(app, segment[1])
    if math.dist((x0, y0), (x1, y1)) < 2:
        return                           # seen end-on: too short to show
    drawLine(x0, y0, x1, y1, fill=color, lineWidth=2, arrowEnd=True)
    drawLabel(label, x1 + 6, y1 - 8, size=12, fill=color, align='left')

def draw2DPolygon(app, points, color, hasBorder, opacity=30):
    # A see-through polygon in 2D. Each point is pulled inside the
    # visible square first (a rough cut, but fine for these shapes).
    viewRange = getViewRange(app)
    coordinates = []
    for (x, y) in points:
        x = max(-viewRange, min(viewRange, x))
        y = max(-viewRange, min(viewRange, y))
        screenX, screenY = project2D(app, x, y)
        coordinates.append(screenX)
        coordinates.append(screenY)
    border = color if hasBorder else None
    drawPolygon(*coordinates, fill=color, opacity=opacity, border=border)

#############################################################
# Rows and sliders (classes Row and Slider)
#############################################################

class Row:
    # One row of the list. source is its text when Enter was last pressed,
    # and the results below it are what that text means: a point, an
    # equation, a tool, a slider, or an error message (the rest are None).

    def __init__(self, color):
        self.text = ''
        self.source = None
        self.visible = True
        self.color = color
        self.clearResults()

    def clearResults(self):
        self.point = None
        self.equation = None
        self.tool = None
        self.slider = None
        self.error = None

    def copy(self):
        # A separate row for the undo history. Its tool and slider objects
        # are shared, which is safe: they are replaced, never changed.
        other = Row(self.color)
        other.text = self.text
        other.source = self.source
        other.visible = self.visible
        other.point = self.point
        other.equation = self.equation
        other.tool = self.tool
        other.slider = self.slider
        other.error = self.error
        return other

    def __eq__(self, other):
        # Two rows are equal if they look the same. The results come from
        # the source, so only the slider's knob has to be compared too.
        return (isinstance(other, Row) and self.text == other.text and
                self.source == other.source and
                self.visible == other.visible and
                self.color == other.color and self.slider == other.slider)

    def read(self, app):
        # Works out the results from the source. Slider letters become
        # their values first.
        self.clearResults()
        text = self.source
        if not isSliderText(text.strip()):
            text = applySliders(app, text)
        try:
            kind, result = parseInput(text)
            if kind == 'point':
                self.point = result
            elif kind == 'equation':
                self.equation = result
            elif kind == 'tool':
                result.solve(app)
                self.tool = result
            elif kind == 'slider':
                if isRepeatedSlider(app, self, result.name):
                    raise InputError(f'There is already a {result.name} '
                                     'slider')
                self.slider = result
        except InputError as error:
            self.error = str(error)

class Slider:
    # A letter, its two ends, and its value (where the knob is). ending is
    # the part of the row's text after the value, or None if the text
    # doesn't show the value ("t = 0 to 5").

    def __init__(self, name, low, high, value, ending):
        self.name = name
        self.low = low
        self.high = high
        self.value = value
        self.ending = ending

    def __eq__(self, other):
        return (isinstance(other, Slider) and self.name == other.name and
                self.low == other.low and self.high == other.high and
                self.value == other.value)

    def getFraction(self):
        # How far along the line the knob is, from 0 to 1
        return (self.value - self.low) / (self.high - self.low)

    def moveTo(self, fraction):
        # A new Slider with its knob that far along (undo keeps the old
        # one). The value moves in tidy steps, like 0.1 or 0.02, and the
        # two ends can always be reached.
        if fraction == 0:
            value = self.low
        elif fraction == 1:
            value = self.high
        else:
            step = self.getStep()
            value = self.low + fraction * (self.high - self.low)
            value = rounded(value / step) * step
            value = max(self.low, min(self.high, value))
            value = rounded(value * 10000) / 10000   # not 0.30000000004
        return Slider(self.name, self.low, self.high, value, self.ending)

    def getStep(self):
        # How far the value jumps each time. n counts things, so it moves
        # in whole numbers.
        if self.name == 'n':
            return 1
        for step in SLIDER_STEP_SIZES:
            if step >= (self.high - self.low) / SLIDER_STEPS:
                return step
        return SLIDER_STEP_SIZES[-1]

    def getText(self):
        # The row's text for this value, like "a = 2.5 from 0 to 5"
        return f'{self.name} = {formatSliderValue(self.value)}{self.ending}'

def makeRow(app):
    # Each new row takes the next color in the list
    color = ROW_COLORS[app.nextColorIndex % len(ROW_COLORS)]
    app.nextColorIndex += 1
    return Row(color)

def copyRows(rows):
    result = []
    for row in rows:
        result.append(row.copy())
    return result

def getRowMessages(app, index):
    # The lines shown under a row, each (text, color):
    #   red     : the input could not be read
    #   gray    : an equation the current mode can't draw
    #   dimGray : a tool's results
    row = app.rows[index]
    if row.error != None:
        return [(row.error, 'red')]
    tool = row.tool
    if tool != None:
        lines = []
        for line in tool.lines:
            lines.append((line, 'dimGray'))
        return lines
    if row.equation != None and getDrawPlan(app, row.equation) == None:
        if app.viewMode == '3D':
            return [('Not drawn in 3D: it has no x, y or z', 'gray')]
        else:
            return [('Not drawn in 2D: it has no x or y', 'gray')]
    return []

#############################################################
# Using slider values
#############################################################

def getSlider(app, name):
    # The slider with this letter, or None. Switching its
    # row off hides a range slider's effect.
    for row in app.rows:
        slider = row.slider
        if slider != None and slider.name == name:
            if row.visible or name in NUMBER_LETTERS:
                return slider
    return None

def isRepeatedSlider(app, row, name):
    # True if a different row already has a slider with this letter
    for other in app.rows:
        if (other is not row and other.slider != None and
            other.slider.name == name):
            return True
    return False

def getRange(app, name):
    # What t, u or v runs over: from the slider's low end to its knob, or
    # 0 to 2 pi without a slider
    slider = getSlider(app, name)
    if slider == None:
        return (0, 2 * math.pi)
    return (slider.low, slider.value)

def getXLimits(app):
    # The part of the graph an x slider shows, as (low, knob), or None
    slider = getSlider(app, 'x')
    if slider == None:
        return None
    return (slider.low, slider.value)

def applySliders(app, text):
    # Writes each number letter as its value, e.g. "a*x" -> "(2.5)*x".
    # The ( ) keep a negative value together in things like a^2.
    # Like renameLetters, only whole words are replaced.
    result = ''
    i = 0
    while i < len(text):
        j = i
        while j < len(text) and text[j].isalpha():
            j += 1
        if j == i:
            result += text[i]
            i += 1
        else:
            word = text[i:j]
            slider = getSlider(app, word)
            if slider != None and word in NUMBER_LETTERS:
                word = '(' + formatSliderValue(slider.value) + ')'
            result += word
            i = j
    return result

def formatSliderValue(value):
    # Up to 4 decimals, without useless zeros (2.5000 -> 2.5), and never
    # like 1e-05, which tokenize can't read
    text = f'{value:.4f}'
    while text.endswith('0'):
        text = text[:-1]
    if text.endswith('.'):
        text = text[:-1]
    if text == '-0':
        text = '0'
    return text

#############################################################
# Reading a row
#############################################################

def toolCommand(app, item):
    # Use a selected equation, including one just submitted with Enter.
    name, example = item
    i = app.activeRow
    if i is None:
        return example, None
    if not app.rows[i].text.strip() and i > 0:
        i -= 1
    text = app.rows[i].text.strip()
    if not text or getFirstWord(text) in TOOL_WORDS:
        return example, None
    text = text.replace('f(x,y)', 'z').replace('f(x, y)', 'z').replace('f(x)', 'y')
    try:
        kind, value = parseInput(applySliders(app, text))
        if kind == 'tool':
            kinds = {'Polar curve': PolarCurve, 'Polar surface': PolarSurface,
                     'Parametric curve': ParametricCurve, 'Parametric surface': ParametricSurface}
            if name in kinds and isinstance(value, kinds[name]):
                return text, i
        if kind != 'equation':
            return example, None
        if '=' not in text:
            text = 'z=' + text.removeprefix('func').strip()
        if getSurfaceSide(value) is not None:
            commands = {'Tangent plane': f'tangent {text} at (1,1)',
                        'Volume': f'integral {text} over x 0 to 2, y 0 to 1',
                        'Level curves': f'level {text}',
                        'Critical points': f'critical {text}'}
        else:
            parseFunctionOfX(applySliders(app, text))
            commands = {'Tangent line': f'tangent {text} at 1',
                        'Area': f'integral {text} from 0 to 2',
                        'Riemann sum': f'riemann {text} from 0 to 2 with 8',
                        'Revolve': f'revolve {text} from 0 to 2 around x'}
        if name in commands:
            return commands[name], i
    except InputError:
        pass
    return example, None


def parseInput(text):
    # Decides what a row holds, following the TP0 rules. Returns
    # ('blank', None), ('point', (x, y, z)),
    # ('equation', (leftTokens, rightTokens)), ('tool', Tool object) or
    # ('slider', Slider object).
    s = (text.strip().replace('²', '^2').replace('³', '^3')
         .replace('**', '^').replace('√', 'sqrt').replace('−', '-').replace('×', '*'))
    s = s.replace('f(x,y)', 'z').replace('f(x, y)', 'z').replace('f(x)', 'y')
    if s == '':
        return ('blank', None)
    elif getFirstWord(s) in TOOL_WORDS:
        return ('tool', parseTool(s))
    elif isSliderText(s):
        return ('slider', parseSlider(s))
    elif isParametricText(s):
        return ('tool', parsePlainParametric(s))
    elif s.startswith('point'):
        return ('point', parsePoint(s))
    elif s.startswith('func') or '=' in s:
        return ('equation', parseEquation(s))
    elif s.startswith('(') and ',' in s:
        return ('point', parsePoint(s))
    return ('equation', parseEquation(s))

#############################################################
# Tools: reading a tool row (TP3)
#
# A tool row is a first word, a function, and numbers joined by words,
# e.g. "integral y = x^2 from 0 to 2". The joining words (at, from, to,
# with, around, over) are found first and the text is cut there; then
# each piece is read with the TP2 parsers: parseEquation for the
# function and parseConstant for each number.
# Every parse... function returns a Tool object (see the classes below),
# or raises an InputError.
#############################################################

def parseTool(text):
    word = getFirstWord(text)
    rest = text[len(word):].strip()
    if word == 'tangent':
        return parseTangent(rest)
    elif word == 'integral':
        if findWord(rest, 'over') != -1:
            return parseVolume(rest)
        return parseArea(rest)
    elif word == 'riemann':
        return parseRiemann(rest)
    elif word == 'revolve':
        return parseRevolve(rest)
    elif word == 'level':
        return LevelCurves(parseFunctionOfXY(rest))
    else:
        return CriticalPoints(parseFunctionOfXY(rest))

# ---------- reading polar and parametric rows ----------
#
# These use other letters (t, or u and v, or r and t), but evaluate only
# knows x and y. So the letters are renamed first: the first one becomes
# x and the second one becomes y. Then the TP2 code can read and evaluate
# them as usual.

def isParametricText(text):
    # True if a row without a tool word is polar or parametric: it uses
    # t, u or v, or it is "r = ..." or "z = (something with r)"
    for name in ['t', 'u', 'v', 'r']:
        if findWord(text, name) != -1:
            return True
    return False

def parsePlainParametric(text):
    # The same rows without the tool word, e.g. "(3*cos(t), 3*sin(t))",
    # "x = t, y = t^2", "y = t^2" or "r = 1 + cos(t)". Each is rewritten
    # in the tool's form and read by the tool's own parser.
    if text.startswith('('):
        if findWord(text, 'u') != -1 or findWord(text, 'v') != -1:
            return parseParametricSurface(text)
        return parseParametricCurve(text)
    if findWord(text, 'r') != -1:
        return parsePolar(text)
    functionText, ending = text, ''
    if findWord(text, 'from') != -1:
        functionText, interval = splitAtWord(text, 'from')
        ending = ' from ' + interval
    parts = {}
    for equation in functionText.split(','):
        sides = equation.split('=')
        name = sides[0].strip()
        if len(sides) != 2 or name not in {'x', 'y', 'z'} or name in parts:
            raise InputError('Write x = f(t), y = g(t), '
                             'with commas between them')
        parts[name] = sides[1].strip()
    if 'x' not in parts:
        parts['x'] = 't'                 # "y = t^2" means x = t
    if 'y' not in parts:
        raise InputError('y = (something) is missing')
    coordinates = [parts['x'], parts['y']]
    if 'z' in parts:
        coordinates.append(parts['z'])
    joined = '(' + ', '.join(coordinates) + ')'
    if findWord(joined, 'u') != -1 or findWord(joined, 'v') != -1:
        return parseParametricSurface(joined)
    return parseParametricCurve(joined + ending)

# ---------- reading slider rows ----------

def isSliderText(text):
    # "a = ..." for a number letter, or "t = a to b" for a range letter
    sides = text.split('=')
    if len(sides) != 2 or len(sides[0].strip()) != 1:
        return False
    name = sides[0].strip()
    if name in NUMBER_LETTERS:
        return True
    isRange = findWord(sides[1], 'to') != -1
    return name in RANGE_LETTERS and isRange and 'from' not in sides[1]

def parseSlider(text):
    # a = 2               a number, with ends -10 and 10
    # a = 2 from 0 to 5   a number, with its own ends
    # a = 0 to 5          a number that starts in the middle
    # t = 0 to 2*pi       a range (x, t, u or v); the knob starts at the end
    # Returns a Slider.
    sides = text.split('=')
    name, rest = sides[0].strip(), sides[1].strip()
    ending = None                        # None: the text has no value
    if findWord(rest, 'to') == -1 or findWord(rest, 'from') != -1:
        ending = ''
        valueText = rest
        low, high = SLIDER_LOW, SLIDER_HIGH
        if findWord(rest, 'from') != -1:
            valueText, rangeText = splitAtWord(rest, 'from')
            ending = ' from ' + rangeText
            interval = parseInterval(rangeText)
            low, high = interval
        value = parseConstant(valueText)
        if ending != '' and not low <= value <= high:
            raise InputError('The value must be between the two ends')
        low, high = min(low, value), max(high, value)
    else:
        interval = parseInterval(rest)
        low, high = interval
        value = (low + high) / 2
        if name in RANGE_LETTERS:
            value = high
    return Slider(name, low, high, value, ending)

def parsePolar(text):
    # polar r = f(t)      a curve in 2D, optionally "from a to b"
    # polar z = f(r, t)   a surface in 3D
    parts = text.split('=')
    if len(parts) != 2:
        raise InputError('Write polar r = f(t) or polar z = f(r, t)')
    left = parts[0].strip()
    if left == 'z':
        side = parseParameterSide(parts[1], ['r', 't'])
        return PolarSurface(side)
    if left != 'r':
        raise InputError('Write polar r = f(t) or polar z = f(r, t)')
    functionText, interval = parseOptionalInterval(parts[1])
    side = parseParameterSide(functionText, ['t'])
    return PolarCurve(side, interval[0], interval[1])

def parseParametricCurve(text):
    # curve (f(t), g(t)) in 2D, or curve (f(t), g(t), h(t)) in 3D,
    # optionally "from a to b"
    functionText, interval = parseOptionalInterval(text)
    sides = parseCoordinates(functionText, ['t'])
    if len(sides) not in [2, 3]:
        raise InputError('Write curve (f(t), g(t)), or 3 parts for 3D')
    return ParametricCurve(sides, interval[0], interval[1])

def parseParametricSurface(text):
    # surface (f(u, v), g(u, v), h(u, v)), with u and v from 0 to 2 pi
    sides = parseCoordinates(text, ['u', 'v'])
    if len(sides) != 3:
        raise InputError('Write surface (f(u, v), g(u, v), h(u, v))')
    return ParametricSurface(sides)

def parseOptionalInterval(text):
    # Cuts off "from a to b" at the end. Returns (the rest, interval). The
    # interval is (None, None) if none was written (then the t slider or
    # 0 to 2 pi is used).
    parts = splitAtWord(text, 'from')
    if parts == None:
        return (text, (None, None))
    return (parts[0], parseInterval(parts[1]))

def parseCoordinates(text, names):
    # "(cos(t), sin(t))" -> a list with the tokens of each part
    text = text.strip()
    if not (text.startswith('(') and text.endswith(')')):
        raise InputError('Put ( and ) around the parts, '
                         'with commas between them')
    sides = []
    for part in text[1:-1].split(','):
        side = parseParameterSide(part, names)
        sides.append(side)
    return sides

def parseParameterSide(text, names):
    # The tokens of an expression in the letters in names, renamed to x
    # and y
    renamed = renameLetters(text, names)
    if renamed == None:
        raise InputError(f'Use {" and ".join(names)} here, not x, y or z')
    try:
        tokens = tokenize(renamed)
        if tokens == []:
            raise InputError('A part is missing')
        if '=' in tokens:
            raise InputError('Too many =')
        checkExpression(tokens)
    except InputError as error:
        # Show the letters that were typed, not what they were renamed to
        message = str(error)
        for i in range(len(names)):
            message = message.replace('"' + 'xy'[i] + '"', f'"{names[i]}"')
        raise InputError(message)
    return tuple(tokens)

def renameLetters(text, names):
    # Replaces names[0] by x and names[1] by y, or returns None if the
    # text already has x, y or z. Only whole words are replaced, so the t
    # in sqrt stays. Algorithm: walk through the text; read each word of
    # letters completely, then decide what to write instead of it.
    result = ''
    i = 0
    while i < len(text):
        if text[i].isalpha():
            j = i
            while j < len(text) and text[j].isalpha():
                j += 1
            word = text[i:j]
            if word in {'x', 'y', 'z'}:
                return None
            if word in names:
                word = 'xy'[names.index(word)]
            result += word
            i = j
        else:
            result += text[i]
            i += 1
    return result

def findWord(text, word):
    # Where word appears in text as a whole word, or -1. The characters
    # around it must not be letters, so "at" inside "rotate" doesn't count.
    start = text.find(word)
    while start != -1:
        end = start + len(word)
        letterBefore = start > 0 and text[start - 1].isalpha()
        letterAfter = end < len(text) and text[end].isalpha()
        if not letterBefore and not letterAfter:
            return start
        start = text.find(word, start + 1)
    return -1

def splitAtWord(text, word):
    # "y = x^2 from 0 to 2" split at "from" -> ("y = x^2", "0 to 2"),
    # or None if the word is missing
    i = findWord(text, word)
    if i == -1:
        return None
    return (text[:i].strip(), text[i + len(word):].strip())

def parseFunctionOfX(text):
    # "y = (something with x)" for the 2D tools. Returns the tokens of
    # the x side.
    if text == '':
        raise InputError('The function is missing')
    equation = parseEquation(text)
    left, right = equation
    if left == ('y',) and not usesAny(right, ['y', 'z']):
        return right
    if right == ('y',) and not usesAny(left, ['y', 'z']):
        return left
    raise InputError('Write the function as y = (something with x)')

def parseFunctionOfXY(text):
    # "z = (something with x and y)" for the 3D tools
    if text == '':
        raise InputError('The function is missing')
    equation = parseEquation(text)
    side = getSurfaceSide(equation)
    if side == None:
        raise InputError('Write the function as z = (something with x and y)')
    return side

def parseConstants(texts):
    # Reads each text as a number
    values = []
    for text in texts:
        value = parseConstant(text)
        values.append(value)
    return values

def parseInterval(text, canBeEmpty=False):
    # "0 to 2" -> [0, 2]. An integral may start and
    # end at the same place (its value is 0), so a slider can start there.
    parts = splitAtWord(text, 'to')
    if parts == None:
        raise InputError('Write the interval as a to b')
    values = parseConstants(parts)
    if values[0] > values[1] or (values[0] == values[1] and not canBeEmpty):
        raise InputError('The start must be smaller than the end')
    return values

def parseFunctionFromTo(text):
    # "y = x^2 from 0 to 2" -> (side, 0, 2)
    parts = splitAtWord(text, 'from')
    if parts == None:
        raise InputError('Give the interval: from a to b')
    side = parseFunctionOfX(parts[0])
    interval = parseInterval(parts[1], True)
    return (side, interval[0], interval[1])

def parseTangent(text):
    # tangent y = f(x) at a          -> tangent line (2D)
    # tangent z = f(x, y) at (a, b)  -> tangent plane (3D)
    parts = splitAtWord(text, 'at')
    if parts == None:
        raise InputError('Write tangent (function) at a')
    functionText, whereText = parts
    if whereText.startswith('('):
        if not whereText.endswith(')'):
            raise InputError('Missing )')
        coordinates = whereText[1:-1].split(',')
        if len(coordinates) != 2:
            raise InputError('A tangent plane needs a point (a, b)')
        side = parseFunctionOfXY(functionText)
        values = parseConstants(coordinates)
        return TangentPlane(side, values[0], values[1])
    side = parseFunctionOfX(functionText)
    a = parseConstant(whereText)
    return TangentLine(side, a)

def parseArea(text):
    # integral y = f(x) from a to b
    parsed = parseFunctionFromTo(text)
    side, a, b = parsed
    return Area(side, a, b)

def parseRiemann(text):
    # riemann y = f(x) from a to b with n
    parts = splitAtWord(text, 'with')
    if parts == None:
        raise InputError('Write riemann (function) from a to b with n')
    parsed = parseFunctionFromTo(parts[0])
    count = parseConstant(parts[1])      # 8, or a slider's (7.9)
    count = rounded(count)
    if not 1 <= count <= MAX_RECTANGLES:
        raise InputError(f'n must be a whole number from 1 to {MAX_RECTANGLES}')
    side, a, b = parsed
    return RiemannSum(side, a, b, count)

def parseRevolve(text):
    # revolve y = f(x) from a to b around x   (or around y)
    parts = splitAtWord(text, 'around')
    if parts == None or parts[1] not in ['x', 'y']:
        raise InputError('End with around x or around y')
    parsed = parseFunctionFromTo(parts[0])
    side, a, b = parsed
    return Revolve(side, a, b, parts[1])

def parseVolume(text):
    # integral z = f(x, y) over x a to b, y c to d
    functionText, regionText = splitAtWord(text, 'over')
    side = parseFunctionOfXY(functionText)
    region = regionText.split(',')
    if len(region) != 2:
        raise InputError('Write the region as over x a to b, y c to d')
    xInterval = parseVariableInterval(region[0], 'x')
    yInterval = parseVariableInterval(region[1], 'y')
    return Volume(side, xInterval, yInterval)

def parseVariableInterval(text, name):
    # "x 0 to 2" (when name is 'x') -> [0, 2]
    text = text.strip()
    if getFirstWord(text) != name:
        raise InputError('Write the region as over x a to b, y c to d')
    return parseInterval(text[len(name):], True)

#############################################################
# Classes for the tools
#
# Every tool is an object of its own class. They all inherit from Tool
# and replace only the methods they need, so the rest of the program can
# treat every tool the same way: tool.solve(app), tool.draw2D(app, color)...
# To follow one tool, read its class from top to bottom.
#############################################################

class Tool:
    # What every tool has, until solve fills it in:
    #   mode     : '2D' or '3D', the view the tool opens in. It is drawn
    #              in the other view too: a 2D tool is stretched along z
    #              (like y = x^2 in 3D), and a 3D tool loses its z.
    #   equation : the function, drawn like any equation (or None)
    #   lines    : the result lines shown under the row
    #   extent   : how far the drawing reaches, for zoomToFit (or None)
    usesRange = False                    # does it depend on t, u or v?
    equationOpacity = SURFACE_OPACITY    # how solid its function is drawn
    border = None                        # color of its pieces' edges

    def __init__(self):
        self.mode = None
        self.equation = None
        self.lines = []
        self.extent = None

    def solve(self, app):
        # Works out the results, or raises an InputError
        pass

    def getPolygons(self, app):
        # The flat pieces of its 3D shape
        return []

    def getPolygonColor(self, color):
        return color

    def draw2D(self, app, color):
        # Extra drawing in the 2D view. For a 3D tool: its pieces seen
        # from above (without z).
        if self.mode == '3D':
            for polygon in self.getPolygons(app):
                flatPolygon = []
                for (x, y, z) in polygon:
                    flatPolygon.append((x, y))
                draw2DPolygon(app, flatPolygon, color, False, FLAT_OPACITY)

    def draw3D(self, app, color):
        # Extra drawing on top of everything in the 3D view
        pass

class TangentLine(Tool):
    # tangent y = f(x) at a
    equationOpacity = VOLUME_OPACITY     # (in 3D)

    def __init__(self, side, a):
        super().__init__()
        self.side = side
        self.a = a

    def solve(self, app):
        # The line through (a, f(a)) with the slope of f at a
        side, a = self.side, self.a
        height = evaluate(side, a, 0)
        slope = getSlope(side, a, 0, 'x')
        if height == None or slope == None:
            raise InputError('The function has no slope at x = '
                             + formatShort(a))
        self.height = height
        self.slope = slope
        self.mode = '2D'
        self.equation = (('y',), side)
        self.lines = [f'slope at x = {formatShort(a)}: {formatShort(slope)}',
                      'tangent: y = ' + formatShort(height) +
                      formatSlopeTerm(slope, 'x', a)]

    def draw2D(self, app, color):
        # The line y = f(a) + slope * (x - a) across the square (cut to it),
        # and a dot where it touches the curve
        viewRange = getViewRange(app)
        a, height, slope = self.a, self.height, self.slope
        start = (-viewRange, height + slope * (-viewRange - a))
        end = (viewRange, height + slope * (viewRange - a))
        segment = clipSegmentToBox(start, end, viewRange)
        if segment != None:
            drawGraphLine(app, segment[0], segment[1], TOOL_LINE_COLOR, 2)
        if isInsideBox(app, (a, height)):
            screenX, screenY = project2D(app, a, height)
            drawPointWithLabel(screenX, screenY, formatVector((a, height)),
                               TOOL_LINE_COLOR)

    def getPolygons(self, app):
        # In 3D the line becomes a wall
        r = getViewRange(app)
        start = (-r, self.height + self.slope * (-r - self.a))
        end = (r, self.height + self.slope * (r - self.a))
        segment = clipSegmentToBox(start, end, r)
        if segment == None:
            return []
        return stretch(app, splitLine(segment[0], segment[1], WALL_PIECES))

    def getPolygonColor(self, color):
        return PLANE_COLOR

class TangentPlane(Tool):
    # tangent z = f(x, y) at (a, b)

    def __init__(self, side, a, b):
        super().__init__()
        self.side = side
        self.a = a
        self.b = b

    def solve(self, app):
        # The plane through (a, b, f(a, b)) that tilts like the surface:
        #   z = f(a, b) + (slope in x)(x - a) + (slope in y)(y - b)
        # The surface is f(x, y) - z = 0, whose gradient (slope in x,
        # slope in y, -1) sticks straight out of it; the normal shown is that
        # flipped to point up. The gradient of f, (slope in x, slope in y),
        # points the way f grows fastest.
        side, a, b = self.side, self.a, self.b
        height = evaluate(side, a, b)
        slopeX = getSlope(side, a, b, 'x')
        slopeY = getSlope(side, a, b, 'y')
        if height == None or slopeX == None or slopeY == None:
            raise InputError('The function has no slope at '
                             + formatVector((a, b)))
        self.point = (a, b, height)
        self.slopes = (slopeX, slopeY)
        self.mode = '3D'
        self.equation = (('z',), side)
        self.lines = [
            f'slope in x: {formatShort(slopeX)}, '
            f'slope in y: {formatShort(slopeY)}',
            'plane: z = ' + formatShort(height) +
            formatSlopeTerm(slopeX, 'x', a)
            + formatSlopeTerm(slopeY, 'y', b),
            f'normal: {formatVector((-slopeX, -slopeY, 1))}, '
            f'gradient: {formatVector((slopeX, slopeY))}']

    def getPolygons(self, app):
        # A square patch of the tangent plane around the point, cut into
        # 4 x 4 pieces so it sorts well with the surface it touches
        a, b, height = self.point
        slopeX, slopeY = self.slopes
        half = getViewRange(app) * PLANE_SIZE
        size = 2 * half / 4
        polygons = []
        for i in range(4):
            for j in range(4):
                x0 = a - half + i * size
                y0 = b - half + j * size
                corners = []
                for (x, y) in [(x0, y0), (x0 + size, y0),
                               (x0 + size, y0 + size), (x0, y0 + size)]:
                    corners.append((x, y, height + slopeX * (x - a) +
                                    slopeY * (y - b)))
                polygons.append(corners)
        return polygons

    def getPolygonColor(self, color):
        # Slate gray, so the plane stands out from the surface it touches
        return PLANE_COLOR

    def draw3D(self, app, color):
        # The point where the plane touches, the normal line through it (at
        # right angles to the plane, arrow on the upper side), and the
        # gradient arrow on the floor below it
        point = self.point
        slopeX, slopeY = self.slopes
        length = getViewRange(app) * ARROW_SIZE
        normal = scaleToLength((-slopeX, -slopeY, 1), length)
        below = addVectors(point, scaleToLength(normal, -length))
        drawArrow(app, below, addVectors(point, normal), TOOL_LINE_COLOR,
                  'normal')
        gradient = scaleToLength((slopeX, slopeY, 0), length)
        if gradient != None:                 # no arrow where the slopes are 0
            floorPoint = (point[0], point[1], 0)
            drawArrow(app, floorPoint, addVectors(floorPoint, gradient),
                        X_AXIS_COLOR, 'gradient')
        if isInsideBox(app, point):
            screenX, screenY = project(app, point)
            drawPointWithLabel(screenX, screenY, formatVector(point),
                               TOOL_LINE_COLOR)

    def draw2D(self, app, color):
        # From above: the patch, the point, and the gradient arrow
        super().draw2D(app, PLANE_2D_COLOR)
        x, y, z = self.point
        gradient = scaleToLength(self.slopes, getViewRange(app) * ARROW_SIZE)
        if gradient != None:
            drawArrow(app, (x, y), addVectors((x, y), gradient),
                      X_AXIS_COLOR, 'gradient')
        if isInsideBox(app, (x, y)):
            screenX, screenY = project(app, (x, y))
            drawPointWithLabel(screenX, screenY, formatVector((x, y)),
                               TOOL_LINE_COLOR)

class Area(Tool):
    # integral y = f(x) from a to b
    equationOpacity = VOLUME_OPACITY     # (in 3D)

    def __init__(self, side, a, b):
        super().__init__()
        self.side = side
        self.a = a
        self.b = b

    def solve(self, app):
        # Area between the curve and the x axis, by Simpson's rule
        side, a, b = self.side, self.a, self.b
        points = sampleInterval(side, a, b, SIMPSON_STRIPS)
        if points == None:
            raise InputError('The function needs a value '
                             'at every x from a to b')
        area = simpson(getHeights(points), (b - a) / SIMPSON_STRIPS)
        self.points = points
        self.extent = getExtent([a, b] + getHeights(points))
        self.mode = '2D'
        self.equation = (('y',), side)
        self.lines = [f'area from {formatShort(a)} to {formatShort(b)}: '
                      f'{formatShort(area)} (Simpson\'s rule)']
        if min(getHeights(points)) < 0:
            self.lines.append('area below the x axis counts as negative')

    def draw2D(self, app, color):
        # One see-through polygon between the curve and the x axis: along the
        # curve from a to b, then back along the axis
        points = self.points
        outline = [(self.a, 0)] + points + [(self.b, 0)]
        draw2DPolygon(app, outline, color, False)

    def getPolygons(self, app):
        # In 3D the outline of the area is stretched into a solid
        outline = [(self.a, 0)] + self.points + [(self.b, 0), (self.a, 0)]
        return stretch(app, outline)

class RiemannSum(Tool):
    # riemann y = f(x) from a to b with n
    equationOpacity = VOLUME_OPACITY     # (in 3D)
    border = 'white'                     # so each box can be seen

    def __init__(self, side, a, b, n):
        super().__init__()
        self.side = side
        self.a = a
        self.b = b
        self.n = n

    def solve(self, app):
        # n rectangles of equal width; each is as tall as f at its middle
        side, a, b, n = self.side, self.a, self.b, self.n
        width = (b - a) / n
        rectangles = []
        total = 0
        for k in range(n):
            left = a + k * width
            height = evaluate(side, left + width / 2, 0)
            if height == None:
                raise InputError('No value at x = '
                                 + formatShort(left + width / 2))
            rectangles.append((left, left + width, height))
            total += height * width
        self.rectangles = rectangles
        heights = []
        for (left, right, height) in rectangles:
            heights.append(height)
        self.extent = getExtent([a, b] + heights)
        self.mode = '2D'
        self.equation = (('y',), side)
        self.lines = [f'Riemann sum, {n} rectangles: {formatShort(total)}']
        points = sampleInterval(side, a, b, SIMPSON_STRIPS)
        if points != None:
            exact = simpson(getHeights(points), (b - a) / SIMPSON_STRIPS)
            self.lines.append(f'exact area (Simpson): {formatShort(exact)}')

    def draw2D(self, app, color):
        # Each rectangle goes from the x axis up (or down) to its height
        for (left, right, height) in self.rectangles:
            draw2DPolygon(app, [(left, 0), (right, 0), (right, height),
                                (left, height)], color, True)

    def getPolygons(self, app):
        # In 3D each rectangle is stretched into a tall box
        polygons = []
        for (left, right, height) in self.rectangles:
            polygons += stretch(app, [(left, 0), (right, 0), (right, height),
                                      (left, height), (left, 0)])
        return polygons

class Revolve(Tool):
    # revolve y = f(x) from a to b around x (or y)

    def __init__(self, side, a, b, axis):
        super().__init__()
        self.side = side
        self.a = a
        self.b = b
        self.axis = axis

    def solve(self, app):
        # Volume of the solid made by turning the curve around an axis:
        #   around x: disks.  Each thin slice is a disk of radius f(x), so
        #             volume = integral of pi * f(x)^2
        #   around y: shells. Each thin slice is a tube of radius |x| and
        #             height |f(x)|, so
        #             volume = integral of 2 * pi * |x| * |f(x)|
        # Both integrals use Simpson's rule.
        side, a, b, axis = self.side, self.a, self.b, self.axis
        points = sampleInterval(side, a, b, SIMPSON_STRIPS)
        if points == None:
            raise InputError('The function needs a value '
                             'at every x from a to b')
        values = []
        for (x, height) in points:
            if axis == 'x':
                values.append(math.pi * height ** 2)
            else:
                values.append(2 * math.pi * abs(x) * abs(height))
        volume = simpson(values, (b - a) / SIMPSON_STRIPS)
        method = 'disks' if axis == 'x' else 'shells'
        self.profile = sampleInterval(side, a, b, REVOLVE_STEPS)
        self.extent = getExtent([a, b] + getHeights(points))
        self.mode = '3D'
        self.lines = [f'volume around {axis} ({method}): {formatShort(volume)}'
                      f' = {formatShort(volume / math.pi)} pi']

    def getPolygons(self, app):
        # The solid's surface: the curve turned all the way around the axis.
        # Each piece joins two neighbouring curve points at two neighbouring
        # angles (fewer angles while dragging, to keep turning smooth).
        if self.a == self.b:
            return []                    # nothing to turn
        turns = REVOLVE_TURNS
        if app.isDragging:
            turns = REVOLVE_TURNS // 2
        profile = self.profile
        axis = self.axis
        polygons = []
        for k in range(len(profile) - 1):
            for m in range(turns):
                angle0 = 2 * math.pi * m / turns
                angle1 = 2 * math.pi * (m + 1) / turns
                polygons.append([turnPoint(profile[k], angle0, axis),
                                 turnPoint(profile[k + 1], angle0, axis),
                                 turnPoint(profile[k + 1], angle1, axis),
                                 turnPoint(profile[k], angle1, axis)])
        return polygons

    def draw3D(self, app, color):
        # The curve that was turned, on the floor, so you can see where the
        # solid came from
        profile = self.profile
        for k in range(len(profile) - 1):
            start = (profile[k][0], profile[k][1], 0)
            end = (profile[k + 1][0], profile[k + 1][1], 0)
            segment = clipSegmentToBox(start, end, getViewRange(app))
            if segment != None:
                drawGraphLine(app, segment[0], segment[1], TOOL_LINE_COLOR, 2)

class Volume(Tool):
    # integral z = f(x, y) over x a to b, y c to d.
    # The surface itself is drawn see-through, so the columns under it show.
    equationOpacity = VOLUME_OPACITY
    border = 'white'                     # so each column can be seen

    def __init__(self, side, xInterval, yInterval):
        super().__init__()
        self.side = side
        self.xInterval = xInterval
        self.yInterval = yInterval

    def solve(self, app):
        # A 20 x 20 Riemann sum: add up (height at the middle) * (area) of
        # every little rectangle. Drawn as 10 x 10 columns.
        side = self.side
        (x0, x1), (y0, y1) = self.xInterval, self.yInterval
        columns = getColumns(side, x0, x1, y0, y1, VOLUME_STEPS)
        if columns == None:
            raise InputError('The function needs a value '
                             'everywhere in the region')
        volume = 0
        for (left, right, front, back, height) in columns:
            volume += (right - left) * (back - front) * height
        self.columns = getColumns(side, x0, x1, y0, y1, COLUMN_STEPS)
        heights = []
        for column in self.columns:
            heights.append(column[4])
        self.extent = getExtent([x0, x1, y0, y1] + heights)
        self.mode = '3D'
        self.equation = (('z',), side)   # drawn see-through (see above)
        self.lines = [f'volume ({VOLUME_STEPS} x {VOLUME_STEPS} Riemann sum): '
                      f'{formatShort(volume)}']

    def getPolygons(self, app):
        # Each column is a box from the floor (z = 0) up to its height: its
        # top, and a side above each edge of its base
        polygons = []
        for (x0, x1, y0, y1, height) in self.columns:
            if x0 == x1 or y0 == y1:
                continue                 # an empty region has no columns
            base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            top = []
            for (x, y) in base:
                top.append((x, y, height))
            polygons.append(top)
            for k in range(4):
                xa, ya = base[k]
                xb, yb = base[(k + 1) % 4]
                polygons.append([(xa, ya, 0), (xb, yb, 0), (xb, yb, height),
                                 (xa, ya, height)])
        return polygons

    def draw3D(self, app, color):
        # The edge of the region, on the floor and lifted to the surface,
        # with a line joining them at each corner. The volume is what is
        # between the two.
        (x0, x1), (y0, y1) = self.xInterval, self.yInterval
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for k in range(4):
            start, end = corners[k], corners[(k + 1) % 4]
            for m in range(COLUMN_STEPS):
                a = pointBetween(start, end, m / COLUMN_STEPS)
                b = pointBetween(start, end, (m + 1) / COLUMN_STEPS)
                self.drawEdge(app, (a[0], a[1], 0), (b[0], b[1], 0))
                self.drawEdge(app, self.lift(a), self.lift(b))
            self.drawEdge(app, (start[0], start[1], 0), self.lift(start))

    def lift(self, point):
        # The point of the surface above (x, y), or None
        z = evaluate(self.side, point[0], point[1])
        if z == None:
            return None
        return (point[0], point[1], z)

    def drawEdge(self, app, start, end):
        if start != None and end != None and start != end:
            segment = clipSegmentToBox(start, end, getViewRange(app))
            if segment != None:
                drawGraphLine(app, segment[0], segment[1],
                                TOOL_LINE_COLOR, 2)

    def draw2D(self, app, color):
        # From above: the region
        (x0, x1), (y0, y1) = self.xInterval, self.yInterval
        draw2DPolygon(app, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color,
                      True)

class LevelCurves(Tool):
    # level z = f(x, y)

    def __init__(self, side):
        super().__init__()
        self.side = side

    def solve(self, app):
        # Picks the heights for the level curves: a nice step (like the axis
        # numbers) that gives about LEVEL_COUNT curves between the lowest and
        # highest value in view. The curves themselves are found by
        # updateSamples, since they depend on the zoom.
        side = self.side
        viewRange = getViewRange(app)
        low, high = getValueRange(sampleGrid(side, viewRange, LEVEL_STEPS),
                                  viewRange)
        if low == None or high - low < 0.000001:
            raise InputError('The function is flat in view: no level curves')
        step = getNiceStep((high - low) / LEVEL_COUNT)
        levels = []
        k = math.ceil(low / step)
        while k * step < high:
            if k * step > low:
                levels.append(k * step)
            k += 1
        texts = []
        for level in levels:
            texts.append(formatShort(level))
        self.levels = tuple(levels)
        self.mode = '3D'
        self.equation = (('z',), side)
        self.lines = ['level curves at z = ' + ', '.join(texts)]

    def getKey(self, app):
        # Level curves depend on the function, its levels, and the zoom range
        return getSampleKey(app, 'level', (self.side, self.levels))

    def drawLevels(self, app, color):
        # Level curves lie on the floor (z = 0) like a contour map, in dark
        # shades of the row's color (lighter for higher levels).
        key = self.getKey(app)
        if key in app.samples:
            count = len(self.levels)
            for (levelIndex, start, end) in app.samples[key]:
                brightness = 0.2 + 0.5 * levelIndex / max(1, count - 1)
                red, green, blue = getShade(color, brightness)
                drawGraphLine(app, flat(app, start[0], start[1]),
                              flat(app, end[0], end[1]),
                              rgb(red, green, blue), 2)

    def draw2D(self, app, color):
        self.drawLevels(app, color)

class CriticalPoints(Tool):
    # critical z = f(x, y)

    def __init__(self, side):
        super().__init__()
        self.side = side

    def solve(self, app):
        # Critical points are where both slopes are 0. Newton's method finds
        # one from each start on a 7 x 7 grid across the view; the same point
        # is often found from several starts, so repeats are dropped. Then the
        # second derivative test names each one.
        side = self.side
        viewRange = getViewRange(app)
        step = 2 * viewRange / CRITICAL_STARTS
        found = []
        seen = set()
        for i in range(CRITICAL_STARTS + 1):
            for j in range(CRITICAL_STARTS + 1):
                point = findCriticalPoint(side, -viewRange + i * step,
                                          -viewRange + j * step)
                if point != None and isInsideBox(app, point):
                    # Points that agree to 3 decimals are the same point.
                    # A set finds repeats at once, with no list search.
                    key = (rounded(point[0] * 1000), rounded(point[1] * 1000))
                    if key not in seen:
                        seen.add(key)
                        found.append(point)
        points = []
        for kind in CRITICAL_KINDS:          # list maxes first, then mins, ...
            for (x, y) in found:
                if classifyCriticalPoint(side, x, y) == kind:
                    points.append((x, y, evaluate(side, x, y), kind))
        self.points = points
        self.mode = '3D'
        self.equation = (('z',), side)
        self.lines = getCriticalLines(points)

    def draw3D(self, app, color):
        # A dark dot, named min, max or saddle, at each critical point in view
        for (x, y, height, kind) in self.points:
            point = (x, y, height)
            if height != None and isInsideBox(app, point):
                screenX, screenY = project(app, point)
                drawPointWithLabel(screenX, screenY, kind, TOOL_LINE_COLOR)

    def draw2D(self, app, color):
        for (x, y, height, kind) in self.points:
            if isInsideBox(app, (x, y)):
                screenX, screenY = project(app, (x, y))
                drawPointWithLabel(screenX, screenY, kind, TOOL_LINE_COLOR)

class Curve(Tool):
    # What polar and parametric curves share. Each kind has its own
    # getPoint(t), which gives the point of the curve at t (or None).
    usesRange = True

    def __init__(self, a, b):
        super().__init__()
        self.a = a                       # None: use the t slider instead
        self.b = b

    def getMode(self):
        return '2D'

    def solve(self, app):
        # Walks t from a to b in small steps and stores the point at each t
        # (or None where there is no value). Drawing joins neighbours.
        a, b = self.a, self.b
        if a == None:
            a, b = getRange(app, 't')
        self.hasSlider = (self.a == None and
                          getSlider(app, 't') != None)
        points = []
        for k in range(CURVE_STEPS + 1):
            points.append(self.getPoint(a + k * (b - a) / CURVE_STEPS))
        self.mode = self.getMode()
        self.points = points
        self.extent = getFitExtent(points)
        if self.extent == None:
            raise InputError('The curve has no points to draw')
        length = getCurveLength(points)
        self.lines = [f't from {formatShort(a)} to {formatShort(b)}',
                      f'length traced: {formatShort(length)}']
        if jumps(points):
            self.lines.pop()              # a jump has no real length

    def draw(self, app, color, points):
        # Joins neighbouring points, each line cut to the box. A single step
        # longer than the range is a jump (like r = tan(t)), so it is skipped.
        # With a t slider, a dot shows how far the curve has been drawn.
        viewRange = getViewRange(app)
        for k in range(len(points) - 1):
            start, end = points[k], points[k + 1]
            if (start != None and end != None and
                math.dist(start, end) <= viewRange):
                segment = clipSegmentToBox(start, end, viewRange)
                if segment != None:
                    width = len(start)   # 2 in the 2D view, 3 in 3D
                    drawGraphLine(app, segment[0], segment[1], color, width)
        end = points[-1]
        if self.hasSlider and end != None and isInsideBox(app, end):
            screenX, screenY = project(app, end)
            drawCircle(screenX, screenY, 6, fill=color, border='white')

    def draw2D(self, app, color):
        # (a 3D curve loses its z)
        points = []
        for point in self.points:
            if point != None:
                point = (point[0], point[1])
            points.append(point)
        self.draw(app, color, points)

    def draw3D(self, app, color):
        if self.mode == '3D':
            self.draw(app, color, self.points)

    def getPolygons(self, app):
        # In 3D a 2D curve is stretched along z
        if self.mode == '2D':
            return stretch(app, self.points)
        return []

class PolarCurve(Curve):
    # polar r = f(t). It is a parametric curve in disguise: r at angle t
    # is the point x = r cos(t), y = r sin(t).

    def __init__(self, side, a, b):
        super().__init__(a, b)
        self.side = side

    def getPoint(self, t):
        r = evaluate(self.side, t, 0)
        if r == None:
            return None
        return (r * math.cos(t), r * math.sin(t))

class ParametricCurve(Curve):
    # curve (f(t), g(t)) in 2D, or curve (f(t), g(t), h(t)) in 3D

    def __init__(self, sides, a, b):
        super().__init__(a, b)
        self.sides = sides

    def getMode(self):
        if len(self.sides) == 3:
            return '3D'
        return '2D'

    def getPoint(self, t):
        return evaluateAll(self.sides, t, 0)

class Surface(Tool):
    # What polar and parametric surfaces share: a grid of points over two
    # letters, here called u and v. Each kind has its own getPoint(u, v).
    usesRange = True

    def solve(self, app):
        # A grid of points. polar z = f(r, t) uses r from 0 to
        # POLAR_SURFACE_RADIUS and t; a parametric surface uses u and v. Each
        # goes from 0 to 2 pi, or over its slider. Drawing fills each square.
        (u0, u1), (v0, v1) = self.getRanges(app)
        grid = []
        allPoints = []
        for i in range(PATCH_STEPS + 1):
            line = []
            for j in range(PATCH_STEPS + 1):
                u = u0 + (u1 - u0) * i / PATCH_STEPS
                v = v0 + (v1 - v0) * j / PATCH_STEPS
                line.append(self.getPoint(u, v))
            grid.append(line)
            allPoints += line
        self.grid = grid
        self.extent = getFitExtent(allPoints)
        if self.extent == None:
            raise InputError('The surface has no points to draw')
        self.mode = '3D'
        names = self.letters
        firstRange = f'{formatShort(u0)} to {formatShort(u1)}'
        secondRange = f'{formatShort(v0)} to {formatShort(v1)}'
        self.lines = [f'{names[0]} from {firstRange}, '
                      f'{names[1]} from {secondRange}']

    def getPolygons(self, app):
        # One 4-sided piece per grid square (every other line of the grid
        # while dragging). Squares with a missing corner are skipped.
        step = 2 if app.isDragging else 1
        grid = self.grid
        polygons = []
        for i in range(0, PATCH_STEPS, step):
            for j in range(0, PATCH_STEPS, step):
                corners = [grid[i][j], grid[i + step][j],
                           grid[i + step][j + step], grid[i][j + step]]
                if None not in corners:
                    polygons.append(corners)
        return polygons

class PolarSurface(Surface):
    # polar z = f(r, t). u is the distance r and v is the angle t, so
    # x = r cos(t) and y = r sin(t).
    letters = 'rt'

    def __init__(self, side):
        super().__init__()
        self.side = side

    def getRanges(self, app):
        return ((0, POLAR_SURFACE_RADIUS), getRange(app, 't'))

    def getPoint(self, u, v):
        z = evaluate(self.side, u, v)
        if z == None:
            return None
        return (u * math.cos(v), u * math.sin(v), z)

class ParametricSurface(Surface):
    # surface (f(u, v), g(u, v), h(u, v))
    letters = 'uv'

    def __init__(self, sides):
        super().__init__()
        self.sides = sides

    def getRanges(self, app):
        return (getRange(app, 'u'), getRange(app, 'v'))

    def getPoint(self, u, v):
        return evaluateAll(self.sides, u, v)

#############################################################
# Samples (worked out once and kept in app.samples)
#############################################################

def computeSamples(key):
    kind, side, viewRange, steps = key
    if kind == 'surface':
        return sampleSurface(side, viewRange)
    elif kind == 'curve':
        return sampleFlatCurve(side, viewRange)
    elif kind == 'level':
        tokens, levels = side
        return sampleLevelCurves(tokens, levels, viewRange)
    return sampleImplicitSurface(side, viewRange, steps)

def getSampleKeys(app, row):
    # The keys of every sample needed to draw a row
    keys = []
    if isinstance(row.tool, LevelCurves):
        keys.append(row.tool.getKey(app))
    equation = getRowEquation(app, row)
    plan = None
    if equation != None:
        plan = getDrawPlan(app, equation)
    if plan != None:
        kind, side = plan
        if kind == 'implicit':           # a fine and a coarse grid
            for steps in [IMPLICIT_STEPS, IMPLICIT_DRAG_STEPS]:
                keys.append(getSampleKey(app, kind, side, steps))
        else:
            keys.append(getSampleKey(app, kind, side))
    return keys

def updateSamples(app):
    # Works out the samples every row needs, and keeps them in app.samples
    # so redrawAll (many times a second) does not recompute them. Samples
    # already worked out are reused.
    if len(app.samples) > MAX_SAMPLES:
        app.samples = {}         # dragging a slider makes a lot of them
    for row in app.rows:
        for key in getSampleKeys(app, row):
            if key not in app.samples:
                app.samples[key] = computeSamples(key)
