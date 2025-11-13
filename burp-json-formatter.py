"""
Burp Suite Extension: JSON Formatter & Prettifier
Formats and prettifies all JSON responses in Burp Repeater
Supports regular JSON and Server-Sent Events (SSE) with JSON payloads
"""

from burp import IBurpExtender, IMessageEditorTabFactory, IMessageEditorTab, IMessageEditorController
from java.io import PrintWriter
from javax.swing import JPanel, JScrollPane, BorderFactory, JTextPane, JTextField, JButton, JLabel
from javax.swing.text import StyledDocument, StyleConstants, Highlighter, DefaultHighlighter
from java.awt import BorderLayout, Color, Font, FlowLayout
from java.awt.event import ActionListener, KeyListener, KeyEvent
import json
import re

# Action listener classes for search functionality
class SearchActionListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        self._tab._performSearch()

class PreviousActionListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        self._tab._goToPreviousMatch()

class NextActionListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        self._tab._goToNextMatch()

class ClearActionListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        self._tab._clearSearch()

class SearchKeyListener(KeyListener):
    def __init__(self, tab):
        self._tab = tab
    def keyPressed(self, e):
        if e.getKeyCode() == KeyEvent.VK_ENTER:
            self._tab._performSearch()
    def keyReleased(self, e):
        pass
    def keyTyped(self, e):
        pass

class BurpExtender(IBurpExtender, IMessageEditorTabFactory):
    
    def registerExtenderCallbacks(self, callbacks):
        # Keep a reference to the callbacks object
        self._callbacks = callbacks
        
        # Get the helpers object
        self._helpers = callbacks.getHelpers()
        
        # Set the extension name
        callbacks.setExtensionName("JSON Formatter & Prettifier")
        
        # Register ourselves as a message editor tab factory
        callbacks.registerMessageEditorTabFactory(self)
        
        # Get output streams for debugging
        self._stdout = PrintWriter(callbacks.getStdout(), True)
        self._stderr = PrintWriter(callbacks.getStderr(), True)
        
        self._stdout.println("JSON Formatter extension loaded successfully!")
        self._stdout.println("Extension will format JSON responses in Repeater and other message editors.")
        self._stdout.println("Supports regular JSON and Server-Sent Events (SSE) with JSON payloads.")
        self._stdout.println("The 'JSON Formatted' tab will appear for all responses with a body.")
        
    def createNewInstance(self, controller, editable):
        # Create a new instance of our custom tab
        return JsonFormatterTab(self, controller, editable)


class JsonFormatterTab(IMessageEditorTab):
    
    def __init__(self, extender, controller, editable):
        self._extender = extender
        self._helpers = extender._helpers
        self._callbacks = extender._callbacks
        self._controller = controller
        self._editable = editable
        
        # Create a custom panel with syntax highlighting
        self._panel = JPanel(BorderLayout())
        
        # Create search panel
        searchPanel = self._createSearchPanel()
        self._panel.add(searchPanel, BorderLayout.NORTH)
        
        # Create text pane
        self._textPane = JTextPane()
        self._textPane.setEditable(False)
        self._textPane.setFont(Font(Font.MONOSPACED, Font.PLAIN, 12))
        self._textPane.setBackground(Color(30, 30, 30))  # Dark background
        self._textPane.setForeground(Color(255, 255, 255))  # Light text
        
        # Create scroll pane
        scrollPane = JScrollPane(self._textPane)
        scrollPane.setBorder(BorderFactory.createTitledBorder("Formatted JSON"))
        self._panel.add(scrollPane, BorderLayout.CENTER)
        
        # Get the styled document
        self._doc = self._textPane.getStyledDocument()
        
        # Store original content for search
        self._originalContent = ""
        self._searchMatches = []
        self._currentMatchIndex = -1
        
        # Create styles for syntax highlighting
        self._setupStyles()
        
        # Add search highlight style
        self._highlighter = self._textPane.getHighlighter()
        self._searchHighlightPainter = DefaultHighlighter.DefaultHighlightPainter(Color(255, 255, 0))  # Yellow highlight
        self._currentHighlightPainter = DefaultHighlighter.DefaultHighlightPainter(Color(255, 200, 0))  # Orange for current match
        
    def _setupStyles(self):
        """Setup color styles for JSON syntax highlighting"""
        self._styles = {}
        
        # Key style (property names) - Light Blue
        keyStyle = self._doc.addStyle("key", None)
        StyleConstants.setForeground(keyStyle, Color(100, 200, 255))
        StyleConstants.setBold(keyStyle, True)
        self._styles['key'] = keyStyle
        
        # String style - Light Green
        stringStyle = self._doc.addStyle("string", None)
        StyleConstants.setForeground(stringStyle, Color(150, 255, 150))
        self._styles['string'] = stringStyle
        
        # Number style - Orange
        numberStyle = self._doc.addStyle("number", None)
        StyleConstants.setForeground(numberStyle, Color(255, 180, 100))
        self._styles['number'] = numberStyle
        
        # Boolean style - Purple
        booleanStyle = self._doc.addStyle("boolean", None)
        StyleConstants.setForeground(booleanStyle, Color(200, 150, 255))
        StyleConstants.setBold(booleanStyle, True)
        self._styles['boolean'] = booleanStyle
        
        # Null style - Red
        nullStyle = self._doc.addStyle("null", None)
        StyleConstants.setForeground(nullStyle, Color(255, 100, 100))
        StyleConstants.setBold(nullStyle, True)
        self._styles['null'] = nullStyle
        
        # Punctuation style - White
        punctStyle = self._doc.addStyle("punct", None)
        StyleConstants.setForeground(punctStyle, Color(255, 255, 255))
        self._styles['punct'] = punctStyle
        
        # Default style - White
        defaultStyle = self._doc.addStyle("default", None)
        StyleConstants.setForeground(defaultStyle, Color(255, 255, 255))
        self._styles['default'] = defaultStyle
        
        # Header style for SSE - Cyan
        headerStyle = self._doc.addStyle("header", None)
        StyleConstants.setForeground(headerStyle, Color(100, 255, 255))
        StyleConstants.setBold(headerStyle, True)
        self._styles['header'] = headerStyle
        
        # Event number style - Yellow
        eventStyle = self._doc.addStyle("event", None)
        StyleConstants.setForeground(eventStyle, Color(255, 255, 100))
        StyleConstants.setBold(eventStyle, True)
        self._styles['event'] = eventStyle
    
    def _createSearchPanel(self):
        """Create the search panel with text field and buttons"""
        searchPanel = JPanel(FlowLayout(FlowLayout.LEFT))
        searchPanel.setBackground(Color(40, 40, 40))
        
        # Search label
        searchLabel = JLabel("Search:")
        searchLabel.setForeground(Color(255, 255, 255))
        searchPanel.add(searchLabel)
        
        # Search text field
        self._searchField = JTextField(20)
        self._searchField.setBackground(Color(50, 50, 50))
        self._searchField.setForeground(Color(255, 255, 255))
        self._searchField.setCaretColor(Color(255, 255, 255))
        searchPanel.add(self._searchField)
        
        # Search button
        searchButton = JButton("Search")
        searchButton.setBackground(Color(60, 60, 60))
        searchButton.setForeground(Color(255, 255, 255))
        searchPanel.add(searchButton)
        
        # Previous button
        prevButton = JButton("Previous")
        prevButton.setBackground(Color(60, 60, 60))
        prevButton.setForeground(Color(255, 255, 255))
        searchPanel.add(prevButton)
        
        # Next button
        nextButton = JButton("Next")
        nextButton.setBackground(Color(60, 60, 60))
        nextButton.setForeground(Color(255, 255, 255))
        searchPanel.add(nextButton)
        
        # Clear button
        clearButton = JButton("Clear")
        clearButton.setBackground(Color(60, 60, 60))
        clearButton.setForeground(Color(255, 255, 255))
        searchPanel.add(clearButton)
        
        # Match count label
        self._matchLabel = JLabel("")
        self._matchLabel.setForeground(Color(200, 200, 200))
        searchPanel.add(self._matchLabel)
        
        # Add action listeners
        searchListener = SearchActionListener(self)
        searchButton.addActionListener(searchListener)
        prevButton.addActionListener(PreviousActionListener(self))
        nextButton.addActionListener(NextActionListener(self))
        clearButton.addActionListener(ClearActionListener(self))
        
        # Add key listener for Enter key
        self._searchField.addKeyListener(SearchKeyListener(self))
        
        return searchPanel
    
    def _performSearch(self):
        """Perform search and highlight matches"""
        searchText = self._searchField.getText().strip()
        
        # Clear previous highlights
        self._highlighter.removeAllHighlights()
        self._searchMatches = []
        self._currentMatchIndex = -1
        self._matchLabel.setText("")
        
        if not searchText:
            return
        
        try:
            # Get the full text from document
            fullText = self._doc.getText(0, self._doc.getLength())
            
            # Find all matches (case-insensitive)
            pattern = re.compile(re.escape(searchText), re.IGNORECASE)
            matches = list(pattern.finditer(fullText))
            
            if not matches:
                self._matchLabel.setText("No matches found")
                self._matchLabel.setForeground(Color(255, 100, 100))
                return
            
            # Store match positions
            for match in matches:
                start = match.start()
                end = match.end()
                self._searchMatches.append((start, end))
            
            # Highlight all matches
            for start, end in self._searchMatches:
                try:
                    self._highlighter.addHighlight(start, end, self._searchHighlightPainter)
                except Exception:
                    pass
            
            # Go to first match
            if self._searchMatches:
                self._currentMatchIndex = 0
                self._highlightCurrentMatch()
                self._updateMatchLabel()
                
        except Exception as e:
            self._matchLabel.setText("Search error: " + str(e))
            self._matchLabel.setForeground(Color(255, 100, 100))
    
    def _highlightCurrentMatch(self):
        """Highlight the current match and scroll to it"""
        if self._currentMatchIndex < 0 or self._currentMatchIndex >= len(self._searchMatches):
            return
        
        # Remove current match highlight
        highlights = self._highlighter.getHighlights()
        for i in range(len(highlights)):
            highlight = highlights[i]
            if highlight.getPainter() == self._currentHighlightPainter:
                self._highlighter.removeHighlight(highlight)
        
        # Add highlight for current match
        start, end = self._searchMatches[self._currentMatchIndex]
        try:
            self._highlighter.addHighlight(start, end, self._currentHighlightPainter)
            
            # Scroll to current match
            self._textPane.setCaretPosition(start)
            self._textPane.moveCaretPosition(end)
        except Exception:
            pass
    
    def _goToNextMatch(self):
        """Go to the next match"""
        if not self._searchMatches:
            return
        
        self._currentMatchIndex = (self._currentMatchIndex + 1) % len(self._searchMatches)
        self._highlightCurrentMatch()
        self._updateMatchLabel()
    
    def _goToPreviousMatch(self):
        """Go to the previous match"""
        if not self._searchMatches:
            return
        
        self._currentMatchIndex = (self._currentMatchIndex - 1) % len(self._searchMatches)
        self._highlightCurrentMatch()
        self._updateMatchLabel()
    
    def _updateMatchLabel(self):
        """Update the match count label"""
        if self._searchMatches:
            count = len(self._searchMatches)
            current = self._currentMatchIndex + 1
            self._matchLabel.setText("Match {}/{}".format(current, count))
            self._matchLabel.setForeground(Color(100, 255, 100))
        else:
            self._matchLabel.setText("")
    
    def _clearSearch(self):
        """Clear search highlights"""
        self._highlighter.removeAllHighlights()
        self._searchField.setText("")
        self._searchMatches = []
        self._currentMatchIndex = -1
        self._matchLabel.setText("")
        
    def getTabCaption(self):
        return "JSON Formatted"
    
    def getUiComponent(self):
        return self._panel
    
    def isEnabled(self, content, isRequest):
        # Only enable for responses, not requests
        if isRequest:
            return False
        
        if content is None or len(content) == 0:
            return False
        
        try:
            # Analyze the response
            responseInfo = self._helpers.analyzeResponse(content)
            bodyOffset = responseInfo.getBodyOffset()
            
            # Show tab if there's a response body
            # We'll handle JSON detection and formatting in setMessage
            if bodyOffset < len(content):
                bodyBytes = content[bodyOffset:]
                if len(bodyBytes) > 0:
                    # Show tab for any response with a body
                    # We'll format it if it's JSON, or show a message if it's not
                    return True
            
            return False
            
        except Exception as e:
            # Log error but don't crash
            try:
                self._extender._stderr.println("Error in isEnabled: " + str(e))
            except:
                pass
            return False
    
    def setMessage(self, content, isRequest):
        if content is None:
            self._doc.remove(0, self._doc.getLength())
            self._clearSearch()
            return
        
        try:
            # Clear previous content and search
            self._doc.remove(0, self._doc.getLength())
            self._clearSearch()
            
            # Analyze the response
            responseInfo = self._helpers.analyzeResponse(content)
            bodyOffset = responseInfo.getBodyOffset()
            
            if bodyOffset >= len(content):
                self._insertText("No response body", self._styles['default'])
                return
            
            # Extract the body
            bodyBytes = content[bodyOffset:]
            if len(bodyBytes) == 0:
                self._insertText("Empty response body", self._styles['default'])
                return
            
            body = self._helpers.bytesToString(bodyBytes)
            body = body.strip()
            
            if not body:
                self._insertText("Empty response body", self._styles['default'])
                return
            
            # Check Content-Type header
            headers = responseInfo.getHeaders()
            contentType = None
            isSSE = False
            isJson = False
            
            for header in headers:
                headerLower = header.lower()
                if 'content-type' in headerLower:
                    contentType = header
                    if 'text/event-stream' in headerLower:
                        isSSE = True
                    elif 'application/json' in headerLower:
                        isJson = True
                    break
            
            bodyTrimmed = body.strip()
            
            # Handle Server-Sent Events (SSE)
            if isSSE:
                jsonEvents, nonJsonLines = self.parseSSE(body)
                if jsonEvents:
                    # Format SSE with JSON events (with colors)
                    self._formatSSEResponseWithColors(jsonEvents, nonJsonLines)
                else:
                    # SSE but no JSON found
                    msg = "Server-Sent Events (SSE) detected, but no JSON events found.\n\n"
                    self._insertText(msg, self._styles['default'])
                    self._insertText("Content-Type: " + (contentType if contentType else "Not specified") + "\n\n", self._styles['header'])
                    self._insertText("SSE Format:\n", self._styles['default'])
                    self._insertText("Lines starting with 'data: ' should contain JSON.\n\n", self._styles['default'])
                    self._insertText("Original content (first 500 chars):\n", self._styles['default'])
                    self._insertText(body[:500] + ("..." if len(body) > 500 else ""), self._styles['default'])
                return
            
            # Handle regular JSON
            # Check if body starts with JSON-like characters
            if not isJson and len(bodyTrimmed) > 0:
                firstChar = bodyTrimmed[0]
                if firstChar == '{' or firstChar == '[':
                    # Try to parse to confirm it's JSON
                    try:
                        json.loads(bodyTrimmed)
                        isJson = True
                    except (ValueError, TypeError):
                        pass
            
            # Try to parse and format JSON
            if isJson:
                try:
                    # Parse JSON
                    jsonObj = json.loads(bodyTrimmed)
                    
                    # Format with indentation
                    formattedJson = json.dumps(jsonObj, indent=4, ensure_ascii=False, sort_keys=False)
                    
                    # Apply syntax highlighting
                    self._highlightJson(formattedJson)
                    
                except (ValueError, TypeError) as e:
                    # If JSON parsing fails, show error with original content
                    errorMsg = "Error parsing JSON: " + str(e) + "\n\nOriginal content:\n" + body[:500] + ("..." if len(body) > 500 else "")
                    self._insertText(errorMsg, self._styles['default'])
            else:
                # Not JSON - show a message
                msg = "This response is not JSON.\n\nContent-Type: "
                self._insertText(msg, self._styles['default'])
                self._insertText((contentType if contentType else "Not specified") + "\n\n", self._styles['header'])
                self._insertText("Body preview (first 200 chars):\n", self._styles['default'])
                self._insertText(body[:200] + ("..." if len(body) > 200 else ""), self._styles['default'])
                
        except Exception as e:
            errorMsg = "Error processing response: " + str(e)
            self._insertText(errorMsg, self._styles['default'])
            try:
                self._extender._stderr.println("Error in setMessage: " + str(e))
            except:
                pass
    
    def _insertText(self, text, style):
        """Insert text with a specific style"""
        try:
            self._doc.insertString(self._doc.getLength(), text, style)
        except Exception:
            # Fallback if styled insert fails
            try:
                self._doc.insertString(self._doc.getLength(), text, self._styles['default'])
            except:
                pass
    
    def _highlightJson(self, jsonText):
        """Apply syntax highlighting to JSON text"""
        # Use regex to find and color different JSON elements
        i = 0
        while i < len(jsonText):
            char = jsonText[i]
            
            # String values (inside quotes)
            if char == '"':
                # Find the end of the string
                end = jsonText.find('"', i + 1)
                if end == -1:
                    self._insertText(jsonText[i], self._styles['punct'])
                    i += 1
                    continue
                
                # Check if it's a key (followed by :)
                substring = jsonText[i:end+1]
                # Check if next non-whitespace is ':'
                afterEnd = end + 1
                while afterEnd < len(jsonText) and jsonText[afterEnd] in ' \t\n':
                    afterEnd += 1
                
                if afterEnd < len(jsonText) and jsonText[afterEnd] == ':':
                    # It's a key
                    self._insertText(substring, self._styles['key'])
                else:
                    # It's a string value
                    self._insertText(substring, self._styles['string'])
                i = end + 1
                continue
            
            # Numbers
            if char.isdigit() or char == '-' or char == '.':
                # Find the end of the number
                end = i
                while end < len(jsonText) and (jsonText[end].isdigit() or jsonText[end] in '-.eE+'):
                    end += 1
                if end > i:
                    num = jsonText[i:end]
                    self._insertText(num, self._styles['number'])
                    i = end
                    continue
            
            # Boolean true
            if jsonText[i:i+4] == 'true' and (i + 4 >= len(jsonText) or jsonText[i+4] in ',}\n] \t'):
                self._insertText('true', self._styles['boolean'])
                i += 4
                continue
            
            # Boolean false
            if jsonText[i:i+5] == 'false' and (i + 5 >= len(jsonText) or jsonText[i+5] in ',}\n] \t'):
                self._insertText('false', self._styles['boolean'])
                i += 5
                continue
            
            # Null
            if jsonText[i:i+4] == 'null' and (i + 4 >= len(jsonText) or jsonText[i+4] in ',}\n] \t'):
                self._insertText('null', self._styles['null'])
                i += 4
                continue
            
            # Punctuation: { } [ ] : ,
            if char in '{}[]:,':
                self._insertText(char, self._styles['punct'])
            else:
                # Default style for everything else (whitespace, etc.)
                self._insertText(char, self._styles['default'])
            
            i += 1
    
    def _formatSSEResponseWithColors(self, jsonEvents, nonJsonLines):
        """Format SSE response with syntax highlighting"""
        # Header
        header = "=" * 80 + "\nServer-Sent Events (SSE) - Formatted JSON Events\n" + "=" * 80 + "\n\n"
        self._insertText(header, self._styles['header'])
        
        if jsonEvents:
            countText = "Found {} JSON event(s):\n\n".format(len(jsonEvents))
            self._insertText(countText, self._styles['default'])
            
            for i, event in enumerate(jsonEvents, 1):
                # Event separator and number
                separator = "-" * 80 + "\n"
                self._insertText(separator, self._styles['punct'])
                eventHeader = "Event #{}\n".format(i)
                self._insertText(eventHeader, self._styles['event'])
                self._insertText(separator, self._styles['punct'])
                
                # Format and highlight JSON
                try:
                    formattedJson = json.dumps(event, indent=4, ensure_ascii=False, sort_keys=False)
                    self._highlightJson(formattedJson)
                    self._insertText("\n\n", self._styles['default'])
                except Exception as e:
                    errorText = "Error formatting event: " + str(e) + "\n\n"
                    self._insertText(errorText, self._styles['default'])
        else:
            self._insertText("No JSON events found in SSE stream.\n\n", self._styles['default'])
        
        if nonJsonLines:
            separator = "-" * 80 + "\n"
            self._insertText(separator, self._styles['punct'])
            self._insertText("Non-JSON lines (for reference):\n", self._styles['default'])
            self._insertText(separator, self._styles['punct'])
            for line in nonJsonLines:
                self._insertText(line + "\n", self._styles['default'])
    
    def getMessage(self):
        # Return the original message (we don't modify it)
        if self._controller.getHttpService() is not None:
            requestResponse = self._controller.getRequestResponse()
            if requestResponse is not None:
                return requestResponse.getResponse()
        return None
    
    def isModified(self):
        # We're read-only, so always return False
        return False
    
    def getSelectedData(self):
        selectedText = self._textPane.getSelectedText()
        if selectedText:
            return self._helpers.stringToBytes(selectedText)
        return None
    
    def parseSSE(self, body):
        """
        Parse Server-Sent Events (SSE) format and extract JSON from data lines.
        SSE format: lines starting with "data: " followed by JSON
        Handles both complete JSON per line and JSON split across multiple lines
        """
        lines = body.split('\n')
        jsonEvents = []
        nonJsonLines = []
        currentDataBuffer = []
        
        for line in lines:
            originalLine = line
            line = line.strip()
            
            # Check if line starts with "data: "
            if line.startswith('data: '):
                dataContent = line[6:]  # Remove "data: " prefix
                dataContent = dataContent.strip()
                
                # Check if it's a special marker like [DONE]
                if dataContent == '[DONE]' or dataContent == '':
                    # If we have buffered data, try to parse it
                    if currentDataBuffer:
                        combinedData = ''.join(currentDataBuffer)
                        try:
                            jsonObj = json.loads(combinedData)
                            jsonEvents.append(jsonObj)
                        except (ValueError, TypeError):
                            # Couldn't parse buffered data, add to non-JSON
                            for buffered in currentDataBuffer:
                                nonJsonLines.append("data: " + buffered)
                        currentDataBuffer = []
                    nonJsonLines.append(originalLine)
                    continue
                
                # Add to buffer (some LLMs split JSON across multiple data lines)
                currentDataBuffer.append(dataContent)
                
                # First, try to parse just this line as complete JSON
                try:
                    jsonObj = json.loads(dataContent)
                    # Successfully parsed this line - add to events and clear buffer
                    jsonEvents.append(jsonObj)
                    currentDataBuffer = []
                    continue
                except (ValueError, TypeError):
                    pass
                
                # If single line didn't work, try parsing the accumulated buffer
                combinedData = ''.join(currentDataBuffer)
                try:
                    jsonObj = json.loads(combinedData)
                    # Successfully parsed combined buffer - add to events and clear buffer
                    jsonEvents.append(jsonObj)
                    currentDataBuffer = []
                except (ValueError, TypeError):
                    # Not valid JSON yet - might be incomplete, keep in buffer
                    pass
            else:
                # Not a data line
                # If we have buffered data when we hit a non-data line, try to parse it
                if currentDataBuffer:
                    combinedData = ''.join(currentDataBuffer)
                    try:
                        jsonObj = json.loads(combinedData)
                        jsonEvents.append(jsonObj)
                    except (ValueError, TypeError):
                        # Couldn't parse, add to non-JSON lines
                        for buffered in currentDataBuffer:
                            nonJsonLines.append("data: " + buffered)
                    currentDataBuffer = []
                
                if line:  # Only add non-empty lines
                    nonJsonLines.append(originalLine)
        
        # Handle any remaining buffered data at the end
        if currentDataBuffer:
            combinedData = ''.join(currentDataBuffer)
            try:
                jsonObj = json.loads(combinedData)
                jsonEvents.append(jsonObj)
            except (ValueError, TypeError):
                for buffered in currentDataBuffer:
                    nonJsonLines.append("data: " + buffered)
        
        return jsonEvents, nonJsonLines
    

