// Warning page shown instead of a website classified as phishing.

const SOURCE_LABELS = {
  model: "Machine learning model",
  block_list: "Administrator blocklist",
  allow_list: "Administrator allowlist",
  popular_domain: "Popular domain rule",
};

document.addEventListener("DOMContentLoaded", async () => {
  const blockedUrl = new URLSearchParams(window.location.search).get("url") || "";

  // textContent (not innerHTML) so a malicious URL can never inject HTML.
  document.getElementById("url").textContent = blockedUrl || "Unknown";

  // Show the stored result details (reasons and probability), if available.
  const result = await chrome.runtime.sendMessage({ type: "GET_RESULT", url: blockedUrl });

  if (result) {
    document.getElementById("source").textContent =
      SOURCE_LABELS[result.decision_source] || result.decision_source;

    if (typeof result.phishing_probability === "number") {
      document.getElementById("probability").textContent =
        `${(result.phishing_probability * 100).toFixed(1)}% (warning threshold ${(result.threshold * 100).toFixed(0)}%)`;
      document.getElementById("probability-row").hidden = false;
    }

    const reasonsList = document.getElementById("reasons");
    (result.reasons || []).slice(0, 4).forEach((reason) => {
      const item = document.createElement("li");
      item.textContent = reason;
      reasonsList.appendChild(item);
    });
    document.getElementById("reasons-block").hidden = reasonsList.children.length === 0;
  }

  // Go back to safety: open a new tab page instead of the dangerous site.
  // (Browser "Back" could return to the phishing URL.)
  document.getElementById("back-button").addEventListener("click", async () => {
    const tab = await chrome.tabs.getCurrent();
    chrome.tabs.update(tab.id, { url: "chrome://newtab/" });
  });

  const learnMoreButton = document.getElementById("learn-more-button");
  const learnMoreContent = document.getElementById("learn-more-content");
  learnMoreButton.addEventListener("click", () => {
    learnMoreContent.hidden = !learnMoreContent.hidden;
    learnMoreButton.textContent = learnMoreContent.hidden ? "Learn more" : "Show less";
  });

  // "Continue anyway" only works after ticking the confirmation box.
  const confirmBox = document.getElementById("confirm-risk");
  const proceedButton = document.getElementById("proceed-button");
  confirmBox.addEventListener("change", () => {
    proceedButton.disabled = !confirmBox.checked;
  });
  proceedButton.addEventListener("click", () => {
    if (confirmBox.checked && blockedUrl) {
      chrome.runtime.sendMessage({ type: "PROCEED_ANYWAY", url: blockedUrl });
    }
  });
});
