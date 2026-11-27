function stampRefreshTime() {
    var stamp = document.getElementById("ts");
    if (stamp) {
        stamp.textContent = "Last refreshed: " + new Date().toLocaleTimeString();
    }
}

stampRefreshTime();

var liveSlot = document.getElementById("live-slot");
if (liveSlot) {
    fetch(window.location.pathname + "?live=1")
        .then(function (response) {
            if (!response.ok) {
                throw new Error("load failed");
            }
            return response.text();
        })
        .then(function (html) {
            var next = new DOMParser().parseFromString(html, "text/html").querySelector(".content");
            if (!next) {
                throw new Error("missing content");
            }
            document.querySelector(".content").replaceWith(next);
            stampRefreshTime();
        })
        .catch(function () {
            liveSlot.textContent = "Could not load this server. Refresh the page to try again.";
        });
}

document.querySelectorAll(".side-nav a").forEach(function (link, i) {
    link.style.animationDelay = (40 + i * 35) + "ms";
    if (link.getAttribute("href") === window.location.pathname) {
        link.classList.add("active");
    }
});
