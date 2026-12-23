
document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);

  const url = params.get("url") || "No URL submitted";
  const verdict = (params.get("verdict") || "unverified").toLowerCase();
  const reason = params.get("reason") || "No additional details available.";

  const heading = document.getElementById("heading");
  const message = document.getElementById("message");
  const urlElement = document.getElementById("url");
  const reasonElement = document.getElementById("reason");

  const backButton = document.getElementById("back-button");
  const learnMoreButton = document.getElementById("learn-more-button");
  const learnMoreContent = document.getElementById("learn-more-content");

  // Display URL details.
  urlElement.textContent = url;
  reasonElement.textContent = reason;

  // Default page state.
  heading.textContent = "Security Check";
  message.textContent = "Enter a URL to check whether the website is safe.";

  learnMoreButton.hidden = true;
  learnMoreContent.hidden = true;

  // Display results only when a valid verdict is provided.
  if (url !== "No URL submitted" && verdict === "phishing") {
    heading.textContent = "Phishing Website Detected!";
    message.textContent =
      "Our security system has identified this link as potentially malicious.";

    learnMoreButton.hidden = false;

  } else if (url !== "No URL submitted" && verdict === "legitimate") {
    heading.textContent = "Website Verified";
    message.textContent =
      "This website was classified as legitimate.";

  } else if (url !== "No URL submitted" && verdict !== "unverified") {
    heading.textContent = "Security Verification Failed";
    message.textContent =
      "This link could not be verified. Please be cautious.";
  }

  // Learn More button.
  learnMoreButton.addEventListener("click", (event) => {
    event.preventDefault();

    learnMoreContent.hidden = !learnMoreContent.hidden;

    learnMoreButton.textContent = learnMoreContent.hidden
      ? "Learn More"
      : "Show Less";
  });

  // Go Back to Safety.
  backButton.addEventListener("click", (event) => {
    event.preventDefault();

    if (window.history.length > 1) {
      window.history.back();
    } else {
      window.location.replace("about:blank");
    }
  });
});
