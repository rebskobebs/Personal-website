# A small stand-in for the cmu_graphics library, so the original 15-112
# term project runs unchanged in a web page (through Pyodide).
#
# It covers only what the project uses: drawRect, drawCircle, drawLine,
# drawPolygon, drawLabel, rgb, runApp, the app object, the event
# handlers, and pygameEvent (used by the project for scrolling).
# Shapes are collected during redrawAll and sent to JavaScript, which
# draws them on a <canvas>. Events come back the same way.

import sys
import json
import inspect
import traceback
import js

__all__ = ['rgb', 'drawRect', 'drawCircle', 'drawLine', 'drawPolygon',
           'drawLabel', 'runApp', 'app', 'pygameEvent', 'rounded']


def rounded(value):
    # CMU Graphics rounds halfway values away from zero.
    return int(value + (0.5 if value >= 0 else -0.5))


class rgb:
    def __init__(self, red, green, blue):
        self.red, self.green, self.blue = int(red), int(green), int(blue)

    def __eq__(self, other):
        return isinstance(other, rgb) and \
            (self.red, self.green, self.blue) == (other.red, other.green, other.blue)

    def __hash__(self):
        return hash((self.red, self.green, self.blue))

    def __repr__(self):
        return f'rgb({self.red}, {self.green}, {self.blue})'


def _color(c):
    if c is None:
        return None
    if isinstance(c, rgb):
        return f'rgb({c.red},{c.green},{c.blue})'
    if isinstance(c, (tuple, list)):
        return f'rgb({int(c[0])},{int(c[1])},{int(c[2])})'
    return str(c)


_shapes = []


def _anchor(x, y, w, h, align):
    # cmu_graphics: align names which point of the shape (x, y) is
    if 'left' in align:
        left = x
    elif 'right' in align:
        left = x - w
    else:
        left = x - w / 2
    if 'top' in align:
        top = y
    elif 'bottom' in align:
        top = y - h
    else:
        top = y - h / 2
    return left, top


def drawRect(left, top, width, height, fill='black', border=None,
             borderWidth=2, opacity=100, align='left-top', **kwargs):
    if width <= 0 or height <= 0:
        raise Exception('width and height must be positive')
    left, top = _anchor(left, top, width, height, align)
    _shapes.append(['R', left, top, width, height, _color(fill),
                    _color(border), borderWidth, opacity])


def drawCircle(cx, cy, radius, fill='black', border=None, borderWidth=2,
               opacity=100, **kwargs):
    if radius <= 0:
        raise Exception('radius must be positive')
    _shapes.append(['C', cx, cy, radius, _color(fill), _color(border),
                    borderWidth, opacity])


def drawLine(x1, y1, x2, y2, fill='black', lineWidth=2, opacity=100,
             arrowStart=False, arrowEnd=False, **kwargs):
    _shapes.append(['L', x1, y1, x2, y2, _color(fill), lineWidth, opacity,
                    bool(arrowStart), bool(arrowEnd)])


def drawPolygon(*coords, fill='black', border=None, borderWidth=2,
                opacity=100, **kwargs):
    _shapes.append(['P', [float(v) for v in coords], _color(fill),
                    _color(border), borderWidth, opacity])


def drawLabel(value, x, y, fill='black', size=12, font='arial', bold=False,
              italic=False, align='center', opacity=100, **kwargs):
    _shapes.append(['T', str(value), x, y, _color(fill), size, bool(bold),
                    bool(italic), align, opacity, str(font)])


class _App:
    def __init__(self):
        self.width = 400
        self.height = 400
        self.stepsPerSecond = 30
        self.paused = False

    def setMaxShapeCount(self, count):
        pass  # no shape limit here

    def stop(self):
        self.paused = True


app = _App()


class _Signal:
    # cmu_graphics' pygameEvent: functions connected here get raw events
    def __init__(self):
        self.handlers = []

    def connect(self, fn):
        self.handlers.append(fn)


pygameEvent = _Signal()


class _WheelEvent:
    flipped = False

    def __init__(self, y):
        self.y = y


_handlers = {}
_NAMES = ['onAppStart', 'redrawAll', 'onMousePress', 'onMouseMove',
          'onMouseDrag', 'onMouseRelease', 'onKeyPress', 'onKeyRelease',
          'onKeyHold', 'onStep']


def _call(name, *args):
    fn = _handlers.get(name)
    if fn is None:
        return
    # some handlers take an extra argument (mouse button, modifiers)
    try:
        count = len(inspect.signature(fn).parameters)
    except (TypeError, ValueError):
        count = len(args) + 1
    fn(app, *args[:max(0, count - 1)])


def _redraw():
    _shapes.clear()
    _call('redrawAll')
    js.cmuDraw(json.dumps(_shapes, separators=(',', ':')))


def runApp(width=400, height=400, **kwargs):
    # the handlers live in the file that called runApp
    caller = sys._getframe(1).f_globals
    for name in _NAMES:
        _handlers[name] = caller.get(name)
    app.width, app.height = width, height
    _call('onAppStart')
    js.cmuReady(app.width, app.height, app.stepsPerSecond)
    _redraw()


def _event(kind, a=None, b=None, button=0):
    # called from JavaScript for every mouse, key, scroll and timer event
    try:
        if kind == 'press':
            _call('onMousePress', a, b, button)
        elif kind == 'move':
            _call('onMouseMove', a, b)
        elif kind == 'drag':
            _call('onMouseDrag', a, b, button)
        elif kind == 'release':
            _call('onMouseRelease', a, b, button)
        elif kind == 'key':
            _call('onKeyPress', a, [])
        elif kind == 'wheel':
            for fn in pygameEvent.handlers:
                fn(_WheelEvent(a), None, app)
        elif kind == 'step':
            if app.paused:
                return
            _call('onStep')
        _redraw()
    except Exception:
        js.cmuError(traceback.format_exc())
