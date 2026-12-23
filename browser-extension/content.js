
let checking = false;

document.addEventListener("click", async (event) => {
  if (event.defaultPrevented || event.button !== 0) return;

  if (
    event.ctrlKey ||
    event.metaKey ||
    event.shiftKey ||
    event.altKey
  ) {
    return;
  }

  // Handle normal HTML and SVG link clicks safely.
  const target = event.target;

  if (!(target instanceof Element)) return;

  const link = target.closest("a[href]");

  if (!link || link.hasAttribute("download")) return;

  if (link.target && link.target.toLowerCase() !== "_self") {
    return;
  }

  let destination;

  try {
    destination = new URL(link.href);
  } catch {
    return;
  }

  if (!["http:", "https:"].includes(destination.protocol)) {
    return;
  }

  if (checking) return;

  event.preventDefault();
  checking = true;

  try {
    const response = await chrome.runtime.sendMessage({
      type: "CHECK_URL",
      url: destination.href
    });

    if (!response || !response.success || !response.result) {
      console.error("URL verification failed.");

      // Do not label an unverified website as phishing.
      window.location.assign(destination.href);
      return;
    }

    const result = response.result;

    console.log("URL verification result:", result);

    // Legitimate websites open normally.
    if (result.verdict === "legitimate") {
      window.location.assign(destination.href);
      return;
    }

    // Only an explicit phishing verdict displays the warning.
    if (result.verdict === "phishing") {
      showWarning(
        destination.href,
        "phishing",
        result.reasons?.join(" ") ||
          "This link was identified as suspicious."
      );
      return;
    }

    // Do not call an unverified URL phishing.
    window.location.assign(destination.href);

  } catch (error) {
    console.error("Extension communication error:", error);

    // If the extension context is unavailable,
    // do not display a false phishing warning.
    window.location.assign(destination.href);

  } finally {
    checking = false;
  }
}, true);


function showWarning(url, verdict, reason) {
  const warningURL = new URL(
    chrome.runtime.getURL("warning.html")
  );

  warningURL.searchParams.set("url", url);
  warningURL.searchParams.set("verdict", verdict);
  warningURL.searchParams.set("reason", reason);

  window.location.assign(warningURL.href);
}
