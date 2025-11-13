# Burp Suite Extension Installation Guide
## JSON Formatter & Prettifier

This guide will walk you through installing the JSON Formatter extension in Burp Suite Professional.

---

## Prerequisites

1. **Burp Suite Professional** (installed and ready to use)
2. **Python/Jython** - Burp Suite needs Jython to run Python extensions
   - Burp Suite includes Jython, but you may need to configure it

---

## Step-by-Step Installation Instructions

### Step 1: Download Jython (if not already configured)

1. Open Burp Suite Professional
2. Go to **Extender** tab → **Options** sub-tab
3. Scroll down to **Python Environment**
4. Check if Jython standalone JAR is configured:
   - If you see a path to a Jython JAR file, you're good to go
   - If not, you need to download it:
     - Click **Download** next to "Jython standalone JAR"
     - Or manually download from: https://www.jython.org/download
     - Recommended version: Jython 2.7.3 or newer
     - After downloading, click **Select file...** and browse to the downloaded JAR file

### Step 2: Locate the Extension File

1. Make sure you have the `burp-json-formatter.py` file saved on your computer
2. Note the full path to the file (e.g., `C:\Users\YourName\Desktop\burp-json-formatter.py`)

### Step 3: Add the Extension to Burp Suite

1. In Burp Suite, go to the **Extender** tab
2. Click on the **Extensions** sub-tab (should be selected by default)
3. Click the **Add** button in the top-left area
4. In the "Load extension" dialog that appears:
   - **Extension type**: Select **Python** from the dropdown
   - **Extension file**: Click **Select file...** and browse to `burp-json-formatter.py`
   - Click **Next**

### Step 4: Verify the Extension Loaded Successfully

1. After clicking **Next**, you should see:
   - **Status**: "Loaded successfully" (green checkmark)
   - **Output**: Should show "JSON Formatter extension loaded successfully!"
   - **Errors**: Should be empty

2. If you see any errors:
   - Check that Jython is properly configured (Step 1)
   - Verify the Python file path is correct
   - Check the **Errors** tab for specific error messages

3. Click **Close** to close the dialog

### Step 5: Verify the Extension is Active

1. In the **Extensions** tab, you should now see:
   - Extension name: "JSON Formatter & Prettifier"
   - Type: Python
   - Status: Enabled (with a green checkmark)

---

## Using the Extension

### How It Works

1. The extension automatically detects JSON responses in Burp Repeater
2. When you send a request in Repeater and receive a JSON response:
   - Go to the **Response** tab
   - You'll see a new tab called **"JSON Formatted"** next to the standard response tabs
   - Click on **"JSON Formatted"** to see the prettified JSON

### Features

- ✅ Automatically detects JSON responses (by Content-Type header or body structure)
- ✅ Formats JSON with proper indentation (4 spaces)
- ✅ Preserves Unicode characters
- ✅ Maintains original key order
- ✅ Shows error messages if JSON parsing fails
- ✅ Works only on responses (not requests)
- ✅ Read-only display (doesn't modify the original response)

---

## Troubleshooting

### Extension won't load

**Problem**: Extension shows "Error loading extension"

**Solutions**:
1. Verify Jython is installed and configured correctly
2. Check that the Python file is not corrupted
3. Look at the **Errors** tab in Burp Suite for specific error messages
4. Make sure the file path doesn't contain special characters

### Extension loads but tab doesn't appear

**Problem**: Extension loads successfully, but no "JSON Formatted" tab appears

**Solutions**:
1. Make sure you're looking at a **response** (not a request) in Repeater
2. Verify the response contains valid JSON
3. Check that the response has `Content-Type: application/json` header OR the body starts with `{` or `[`
4. Try sending a new request to see if the tab appears

### JSON not formatting correctly

**Problem**: Tab appears but JSON looks malformed

**Solutions**:
1. Check if the response is actually valid JSON
2. The extension will show an error message if JSON parsing fails
3. Verify the response body isn't empty

### Extension crashes or stops working

**Problem**: Extension works initially but stops responding

**Solutions**:
1. Go to **Extender** → **Extensions** tab
2. Uncheck the extension to disable it
3. Re-check it to re-enable
4. If problems persist, remove and re-add the extension

---

## Testing the Extension

To test if the extension is working:

1. Open Burp Suite Repeater
2. Send a request to any API that returns JSON (e.g., `https://api.github.com/users/octocat`)
3. In the Response section, look for the **"JSON Formatted"** tab
4. Click on it - you should see nicely formatted JSON with indentation

---

## Additional Notes

- The extension only formats JSON responses; it doesn't modify requests
- The formatted view is read-only
- If you need to edit the response, use the standard "Response" tab
- The extension works with both HTTP/1.1 and HTTP/2 responses
- Large JSON responses may take a moment to format

---

## Support

If you encounter any issues:
1. Check the **Extender** → **Extensions** tab for error messages
2. Check the **Extender** → **Output** tab for extension output
3. Verify your Burp Suite Professional version is up to date
4. Ensure Jython is properly configured

---

**Enjoy your prettified JSON responses! 🎉**

