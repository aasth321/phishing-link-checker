
const API_URL = "http://127.0.0.1:8000/api/v2/check";

// Listen for URL-checking requests from content.js.
chrome.runtime.onMessage.addListener(
  (message, sender, sendResponse) => {

    if (message.type !== "CHECK_URL") {
      return;
    }

    if (!message.url) {
      sendResponse({
        success: false,
        error: "No URL provided."
      });
      return;
    }

    checkURL(message.url)
      .then((result) => {
        console.log("Backend URL result:", result);

        sendResponse({
          success: true,
          result: result
        });
      })
      .catch((error) => {
        console.error("URL check failed:", error);

        sendResponse({
          success: false,
          error: error.message
        });
      });

    // Keep the message channel open for the async response.
    return true;
  }
);


// Send URL to the FastAPI backend.
async function checkURL(url) {

  const response = await fetch(API_URL, {
    method: "POST",

    headers: {
      "Content-Type": "application/json"
    },

    body: JSON.stringify({
      url: url
    })
  });

  // Handle backend errors.
  if (!response.ok) {
    throw new Error(
      `Backend error: ${response.status} ${response.statusText}`
    );
  }

  const result = await response.json();

  // Validate the backend response.
  if (
    !result ||
    !["phishing", "legitimate"].includes(result.verdict)
  ) {
    throw new Error("Invalid response received from backend.");
  }

  return result;
}
