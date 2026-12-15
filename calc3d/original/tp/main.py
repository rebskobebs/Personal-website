# main.py   (run this file)
# 3D Graphing Calculator (15-112 TP3): the app and the controller.
#   - onAppStart, and the actions that change app: rows, undo and redo,
#     sliders, menus, calculator, zoom and rotation
#   - the event handlers for the mouse, keyboard, scrolling and timer
# cmu_graphics finds the handlers in the file that is run, so they are
# here. Uses the other three files.

from cmu_graphics import *
from graphMath import *
from graphTools import *
from graphView import *
# Raw events, used only for scrolling. Older cmu_graphics versions don't
# have pygameEvent; then the app still runs, just without scrolling.
try:
    from cmu_graphics import pygameEvent
except ImportError:
    pygameEvent = None

#############################################################
# Rows, sliders and undo history (classes Row and Slider)
#############################################################

def beginChange(app):
    # Save the rows as they were before a change. Typing several letters
    # into one row counts as one change, so only save once per change.
    if not app.changeOpen:
        app.undoStack.append(copyRows(app.rows))
        app.changeOpen = True

def endChange(app):
    if not app.changeOpen:
        return
    app.changeOpen = False
    if app.undoStack[-1] == app.rows:
        app.undoStack.pop()      # nothing actually changed
    else:
        app.redoStack = []       # a new change replaces anything to redo

def undo(app):
    endChange(app)               # finish any typing first, as its own step
    if app.undoStack == []:
        return
    app.redoStack.append(copyRows(app.rows))
    app.rows = app.undoStack.pop()
    app.activeRow = None
    keepScrollInRange(app)

def redo(app):
    endChange(app)
    if app.redoStack == []:
        return
    app.undoStack.append(copyRows(app.rows))
    app.rows = app.redoStack.pop()
    app.activeRow = None
    keepScrollInRange(app)

#############################################################
# Row actions: focus, cursor, typing (each change is undoable)
#############################################################

def focusRow(app, index):
    # Give a row keyboard focus with the cursor at the end of its text
    app.activeRow = index
    if index != None:
        app.cursor = len(app.rows[index].text)

def setActiveRow(app, index):
    if index != app.activeRow:
        endChange(app)           # leaving a row finishes its edit
        focusRow(app, index)
    scrollToActiveRow(app)

def scrollToActiveRow(app):
    # The row list shows as many rows as fit above the keypad, starting
    # at app.firstVisibleRow. Shift that start so the active row shows.
    keepScrollInRange(app)
    if app.activeRow == None:
        return
    if app.activeRow < app.firstVisibleRow:
        app.firstVisibleRow = app.activeRow
    # (stop at the active row itself, in case it is too tall to fit)
    while (app.firstVisibleRow < app.activeRow and
           not rowFits(app, app.activeRow)):
        app.firstVisibleRow += 1

def keepScrollInRange(app):
    # After rows are removed or restored, don't start past the last row
    if app.firstVisibleRow > len(app.rows) - 1:
        app.firstVisibleRow = len(app.rows) - 1

def insertAt(text, cursor, piece, maxChars):
    # Text editing used by both the rows and the calculator.
    # Puts piece into text at the cursor and moves the cursor past it.
    # Example: "x^|" + "2" -> "x^2|". Returns (newText, newCursor).
    if len(text) + len(piece) > maxChars:
        return (text, cursor)            # too long: no change
    return (text[:cursor] + piece + text[cursor:], cursor + len(piece))

def editText(text, cursor, key, maxChars):
    # What a key does to (text, cursor): arrows move the cursor, Backspace
    # deletes left of it, Delete deletes right of it, and any other single
    # character is typed at it. Returns (newText, newCursor).
    if key == 'left':
        return (text, max(0, cursor - 1))
    elif key == 'right':
        return (text, min(len(text), cursor + 1))
    elif key == 'backspace' and cursor > 0:
        return (text[:cursor - 1] + text[cursor:], cursor - 1)
    elif key == 'delete':
        return (text[:cursor] + text[cursor + 1:], cursor)
    elif key == 'space':
        return insertAt(text, cursor, ' ', maxChars)
    elif len(key) == 1:
        # cmu_graphics already turns Shift+9 into '(' and so on
        return insertAt(text, cursor, key, maxChars)
    return (text, cursor)

def setRowText(app, newText, newCursor):
    # Store the active row's new text (as an undoable change) and cursor
    row = app.rows[app.activeRow]
    if newText != row.text:
        beginChange(app)
        row.text = newText
    app.cursor = newCursor

def insertText(app, text):
    # Type text (e.g. a keypad key like 'sin') into the active row
    if app.activeRow != None:
        row = app.rows[app.activeRow]
        newText, newCursor = insertAt(row.text, app.cursor, text,
                                      MAX_ROW_CHARS)
        setRowText(app, newText, newCursor)

def submitRow(app):
    # Called on Enter: parse the active row and store the result in it
    if app.activeRow == None:
        return
    beginChange(app)
    index = app.activeRow
    row = app.rows[index]
    row.source = row.text
    oldSlider = row.slider
    row.read(app)
    result = row.tool
    if row.error == None and row.text.strip() != '':
        moveFocusAfterSubmit(app, index)
    if row.slider != None:
        slider = row.slider
        if slider.name == 'x':        # show the whole range
            zoomToFit(app, max(abs(slider.low), abs(slider.high)) / 1.1)
    elif row.equation is not None and 'z' in row.equation[0] + row.equation[1]:
        setViewMode(app, '3D')
    elif result != None:
        setViewMode(app, result.mode)     # show the tool's own view
        if result.extent != None:
            zoomToFit(app, result.extent)
    # An error keeps the text and the focus, so it can be fixed. Enter on
    # an empty row just clears it.
    for slider in [oldSlider, row.slider]:
        if slider != None:
            refreshRows(app, slider.name)
    endChange(app)
    scrollToActiveRow(app)       # a message line or a new row may push it

#############################################################
# Sliders
#
# When a knob moves, every row that uses its letter is read again with
# the new value (Row.read). So sliders work in equations, points and
# tools without any of them knowing about sliders.
#############################################################

def refreshRows(app, name):
    # Reads the rows that use a slider's letter again, because that
    # slider was added, moved, hidden or removed
    for row in app.rows:
        if (row.source != None and row.slider == None and
            usesLetter(row, name)):
            row.read(app)

def usesLetter(row, name):
    # A row uses a letter if it is written in it. Parametric graphs always
    # depend on t, u and v, even if one of them isn't written.
    tool = row.tool
    if name in RANGE_LETTERS and tool != None and tool.usesRange:
        return True
    return name != 'x' and findWord(row.source, name) != -1

def moveSlider(app, index, mouseX):
    # Puts the knob under the mouse
    left, top, width, height = getSliderRect(app, index)
    fraction = max(0, min(1, (mouseX - left) / width))
    row = app.rows[index]
    row.slider = row.slider.moveTo(fraction)
    if row.slider.ending != None:        # "a = 2": the text shows the value
        row.text = row.slider.getText()
        row.source = row.text
    refreshRows(app, row.slider.name)

def moveFocusAfterSubmit(app, index):
    isLastRow = (index == len(app.rows) - 1)
    if not isLastRow and app.rows[index + 1].text.strip() == '':
        focusRow(app, index + 1)
    elif isLastRow:
        app.rows.append(makeRow(app))   # the list scrolls to show it
        focusRow(app, len(app.rows) - 1)

    # Otherwise (the next row already has text) focus stays put

def toggleRow(app, index):
    endChange(app)
    beginChange(app)
    app.rows[index].visible = not app.rows[index].visible
    if app.rows[index].slider != None:
        refreshRows(app, app.rows[index].slider.name)
    endChange(app)

def removeRow(app, index):
    endChange(app)
    beginChange(app)
    removed = app.rows.pop(index)
    if removed.slider != None:
        refreshRows(app, removed.slider.name)
    if app.rows == []:
        app.rows.append(makeRow(app))    # always keep one row to type in
    if app.activeRow == index:
        app.activeRow = None
    elif app.activeRow != None and app.activeRow > index:
        app.activeRow -= 1
    endChange(app)
    keepScrollInRange(app)

def pressKeypadKey(app, label):
    # Clicking a key does the same as typing it into the row being edited
    if label == 'other functions':
        app.openMenu = 'Other functions'
    elif label == 'Enter':
        submitRow(app)
    else:
        insertText(app, label)

#############################################################
# Menu actions (Tools, Shapes and Other functions open over the keypad)
#############################################################

def getRowForNewText(app):
    # The row a shape or tool goes into when no row is selected: the last
    # row if it is empty, otherwise a new empty row at the end
    lastIndex = len(app.rows) - 1
    if app.rows[lastIndex].text.strip() == '':
        return lastIndex
    app.rows.append(makeRow(app))
    return len(app.rows) - 1

def putTextInRow(app, text):
    # Put a shape's equation or a tool's ready-made row into the selected
    # row (replacing its text) before submitting it, then
    # close the menu
    if app.activeRow == None:
        setActiveRow(app, getRowForNewText(app))
    beginChange(app)
    app.rows[app.activeRow].text = text
    app.cursor = len(text)
    app.openMenu = None
    scrollToActiveRow(app)

#############################################################
# Calculator actions (calculator mode replaces the right panel)
#############################################################

def toggleCalculator(app):
    app.calcMode = not app.calcMode
    app.openMenu = None
    setActiveRow(app, None)

def calculate(app):
    # Enter in calculator mode: add [expression, result, isError] to the
    # history (kept until the app closes) and clear the input line
    expression = app.calcInput.strip()
    if expression == '':
        return
    try:
        result = '= ' + formatNumber(parseConstant(expression))
        app.calcHistory.append([expression, result, False])
    except InputError as error:
        app.calcHistory.append([expression, str(error), True])
    app.calcInput = ''
    app.calcCursor = 0

def pressCalcKey(app, label):
    if label == 'Enter':
        calculate(app)
    else:
        app.calcInput, app.calcCursor = insertAt(app.calcInput, app.calcCursor,
                                                 label, MAX_CALC_CHARS)

#############################################################
# View actions (zoom, 2D / 3D, Reset, rotation)
#############################################################

def resetView(app):
    # Back to the starting view: angles, spin, and zoom
    app.turnAngle = START_TURN
    app.tiltAngle = START_TILT
    app.spinAngle = 0
    app.zoomIndex = START_ZOOM_INDEX
    app.isDragging = False
    app.lastMouseX = None
    app.lastMouseY = None

def zoomToFit(app, extent):
    # The closest zoom that shows everything up to `extent` from the
    # origin, with a little room to spare
    app.zoomIndex = len(ZOOM_RANGES) - 1
    for i in range(len(ZOOM_RANGES)):
        if ZOOM_RANGES[i] >= extent * 1.1:
            app.zoomIndex = i
            return

def zoom(app, step):
    # Moves through ZOOM_RANGES: -1 zooms in (smaller range), +1 zooms out
    newIndex = app.zoomIndex + step
    app.zoomIndex = max(0, min(len(ZOOM_RANGES) - 1, newIndex))

def setViewMode(app, mode):
    app.viewMode = mode
    app.isDragging = False
    scrollToActiveRow(app)       # notes under rows depend on the mode

def startDrag(app, mouseX, mouseY):
    app.isDragging = True
    app.lastMouseX = mouseX
    app.lastMouseY = mouseY

def rotateView(app, dx, dy):
    # 3D: horizontal drag turns around Z, vertical drag tilts (clamped).
    # 2D: horizontal drag spins the flat graph; there is no tilt.
    if app.viewMode == '3D':
        app.turnAngle = (app.turnAngle + dx * DRAG_SENSITIVITY) % 360
        newTilt = app.tiltAngle + dy * DRAG_SENSITIVITY
        app.tiltAngle = max(MIN_TILT, min(MAX_TILT, newTilt))
    else:
        app.spinAngle = (app.spinAngle + dx * DRAG_SENSITIVITY) % 360

#############################################################
# Model setup
#############################################################

def onAppStart(app):
    app.width = WINDOW_WIDTH
    app.height = WINDOW_HEIGHT
    # cmu_graphics stops at 2000 shapes per frame by default. One surface
    # can be up to 400 squares, so allow enough for many surfaces at once.
    app.setMaxShapeCount(MAX_SHAPES)
    # cmu_graphics redraws on every step even if nothing changed; clicks and
    # keys still redraw right away, so fewer steps just saves work
    app.stepsPerSecond = STEPS_PER_SECOND
    # View: angles, spin, zoom, and drag state; resetView sets them all
    resetView(app)
    app.viewMode = '3D'      # '2D' or '3D'
    # 3D data stays in graph coordinates; only drawing projects it
    app.cubeCorners, app.cubeEdges = makeCubeGeometry()
    # Rows: a list of Row objects. Start with one blank row.
    app.nextColorIndex = 0
    app.rows = [makeRow(app)]
    app.activeRow = 0        # ready for typing when the canvas gets focus
    app.cursor = 0           # cursor position inside the active row's text
    app.firstVisibleRow = 0  # the row list is scrolled to start here
    # Undo history: snapshots of app.rows before / after each change
    app.undoStack = []
    app.redoStack = []
    app.changeOpen = False   # True while a change (e.g. typing) is going on
    # Menus over the keypad: None, 'Tools', 'Shapes', or 'Other functions'
    app.openMenu = None
    app.sliderRow = None     # index of the row whose knob is being dragged
    # Calculator mode; the history lasts until the app is closed
    app.calcMode = False
    app.calcInput = ''
    app.calcCursor = 0
    app.calcHistory = []     # list of [expression, resultText, isError]
    # Worked-out graph samples, keyed by (mode, expression, range)
    app.samples = {}
    # Scrolling: where the mouse is, and scrolling not yet used up
    app.mousePosition = (0, 0)
    app.scrollAmount = 0

#############################################################
# Controller: mouse (handlers change state, never draw)
#############################################################

def onMousePress(app, mouseX, mouseY):
    handleClick(app, mouseX, mouseY)
    updateSamples(app)           # a click may add an equation or zoom

def handleClick(app, mouseX, mouseY):
    # Each click does exactly one thing. The same rectangles are used for
    # drawing.
    button = getButtonAt(mouseX, mouseY)
    if button != None:
        pressButton(app, button)
    elif app.calcMode:
        label = getLabelAt(CALC_KEY_LABELS, getCalcKeyRect, mouseX, mouseY)
        if label != None:
            pressCalcKey(app, label)
        elif pointInRect(mouseX, mouseY, getGraphViewportRect()):
            startDrag(app, mouseX, mouseY)
    elif (app.openMenu != None and
          pointInRect(mouseX, mouseY, getMenuRect())):
        pressMenu(app, mouseX, mouseY)
    else:
        handleRowPanelClick(app, mouseX, mouseY)

def pressButton(app, name):
    if name == 'Reset':
        resetView(app)
    elif name in VIEW_MODES:
        setViewMode(app, name)
    elif name == '-':
        zoom(app, +1)
    elif name == '+':
        zoom(app, -1)
    elif name == 'Calculator':
        toggleCalculator(app)
    elif app.calcMode:
        pass                             # the rest are for the rows only
    elif name == 'Undo':
        undo(app)
    elif name == 'Redo':
        redo(app)
    elif app.openMenu == name:           # Tools or Shapes: open or close
        app.openMenu = None
    else:
        app.openMenu = name

def pressMenu(app, mouseX, mouseY):
    if pointInRect(mouseX, mouseY, getMenuCloseRect()):
        app.openMenu = None
        return
    items, columns, cellHeight, nameSize, textSize = MENUS[app.openMenu]
    for i in range(len(items)):
        rect = getMenuCellRect(columns, cellHeight, i)
        if pointInRect(mouseX, mouseY, rect):
            if app.openMenu == 'Other functions':
                insertText(app, items[i])    # like a keypad key
                app.openMenu = None
            else:
                text = items[i][1]
                if app.openMenu == 'Tools':
                    text, source = toolCommand(app, items[i])
                    # Keep the equation available for another tool or edit.
                    if source is not None and text == app.rows[source].text:
                        setActiveRow(app, source)
                    else:
                        setActiveRow(app, getRowForNewText(app))
                putTextInRow(app, text)
                app.rows[app.activeRow].visible = True
                submitRow(app)
            return

def handleRowPanelClick(app, mouseX, mouseY):
    label = getLabelAt(KEY_LABELS, getKeyRect, mouseX, mouseY)
    sliderIndex = getSliderAt(app, mouseX, mouseY)
    rowIndex = getRowAt(app, mouseX, mouseY)
    if label != None and app.openMenu == None:
        pressKeypadKey(app, label)       # keeps the row's focus
    elif sliderIndex != None:
        startSliderDrag(app, sliderIndex, mouseX)
    elif rowIndex != None:
        handleRowClick(app, rowIndex, mouseX, mouseY)
    else:
        setActiveRow(app, None)          # clicked somewhere else
        if pointInRect(mouseX, mouseY, getGraphViewportRect()):
            startDrag(app, mouseX, mouseY)

def startSliderDrag(app, index, mouseX):
    # The whole drag is one undoable change (onMouseRelease ends it)
    setActiveRow(app, None)
    beginChange(app)
    app.sliderRow = index
    moveSlider(app, index, mouseX)

def handleRowClick(app, index, mouseX, mouseY):
    if pointInRect(mouseX, mouseY, getRemoveRect(app, index)):
        removeRow(app, index)
    elif pointInRect(mouseX, mouseY, getToggleHitRect(app, index)):
        toggleRow(app, index)
    else:
        setActiveRow(app, index)

def onMouseMove(app, mouseX, mouseY):
    # Remember where the mouse is, so scrolling knows what it is over
    app.mousePosition = (mouseX, mouseY)

def onMouseDrag(app, mouseX, mouseY):
    app.mousePosition = (mouseX, mouseY)
    if app.sliderRow != None:
        moveSlider(app, app.sliderRow, mouseX)
        updateSamples(app)
        return
    if not app.isDragging:
        return
    dx = mouseX - app.lastMouseX
    dy = mouseY - app.lastMouseY
    rotateView(app, dx, dy)
    app.lastMouseX = mouseX
    app.lastMouseY = mouseY

def onMouseRelease(app, mouseX, mouseY):
    if app.sliderRow != None:
        app.sliderRow = None
        endChange(app)
    app.isDragging = False
    app.lastMouseX = None
    app.lastMouseY = None

#############################################################
# Controller: scrolling
#
# cmu_graphics has no scroll handler (onMousePress only reports buttons
# 1 to 3), but it passes every raw event to functions connected to its
# pygameEvent signal. main connects handleRawEvent before runApp;
# it only looks at scroll events and changes app like any handler.
#############################################################

def handleRawEvent(event, callUserFn, app):
    # Only scroll-wheel / trackpad scroll events have a 'flipped' attribute
    if hasattr(event, 'flipped'):
        scrollBy(app, event.y)

def scrollBy(app, amount):
    # Positive amount = scrolling up / away. Scrolling is added up, and
    # every SCROLL_PER_STEP of it does one step: over the graph, zoom
    # (up = in); over the rows, move the list (up = toward the top).
    app.scrollAmount += amount
    if abs(app.scrollAmount) < SCROLL_PER_STEP:
        return
    step = -1 if app.scrollAmount > 0 else +1
    app.scrollAmount = 0
    mouseX, mouseY = app.mousePosition
    if mouseX < GRAPH_WIDTH:
        zoom(app, step)
        updateSamples(app)
    elif not app.calcMode and pointInRect(mouseX, mouseY, getRowsAreaRect()):
        newFirst = app.firstVisibleRow + step
        app.firstVisibleRow = max(0, min(len(app.rows) - 1, newFirst))

#############################################################
# Controller: keyboard and timer
#############################################################

def onKeyPress(app, key):
    last = len(app.rows) - 1
    if app.calcMode and key == 'enter':
        calculate(app)
    elif app.calcMode:
        app.calcInput, app.calcCursor = editText(app.calcInput, app.calcCursor,
                                                 key, MAX_CALC_CHARS)
    elif key == 'enter':
        submitRow(app)
    elif app.activeRow == None:
        pass                             # no row to type in
    elif key == 'up' and app.activeRow > 0:
        setActiveRow(app, app.activeRow - 1)
    elif key == 'down' and app.activeRow < last:
        setActiveRow(app, app.activeRow + 1)
    else:
        row = app.rows[app.activeRow]
        newText, newCursor = editText(row.text, app.cursor, key, MAX_ROW_CHARS)
        setRowText(app, newText, newCursor)
    updateSamples(app)           # Enter may have added an equation

def onStep(app):
    # Undo, redo, and 2D/3D can change what needs sampling too
    updateSamples(app)

#############################################################
# Run
#############################################################

def main():
    if pygameEvent != None:
        pygameEvent.connect(handleRawEvent)  # see "Controller: scrolling"
    runApp(width=WINDOW_WIDTH, height=WINDOW_HEIGHT)

main()
