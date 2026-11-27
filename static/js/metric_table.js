var metricLoading = document.getElementById("metric-loading");
if (metricLoading) {
    fetch(window.location.pathname + "?live=1")
        .then(function (response) {
            if (!response.ok) {
                throw new Error("load failed");
            }
            return response.text();
        })
        .then(function (html) {
            var next = new DOMParser().parseFromString(html, "text/html").getElementById("metric-card");
            if (!next) {
                throw new Error("missing table");
            }
            document.getElementById("metric-card").replaceWith(next);
        })
        .catch(function () {
            metricLoading.textContent = "Could not load this metric. Refresh the page to try again.";
        });
}
