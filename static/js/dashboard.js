function toggleMenu(id, trigger) {
    var menu = document.getElementById(id);
    var open = menu.classList.toggle("open");
    if (trigger) {
        trigger.classList.toggle("is-open", open);
    }
}

function toggleSQL(trigger) {
    toggleMenu("sqlServers", trigger);
}

function togglePG(trigger) {
    toggleMenu("pgServers", trigger);
}

function toggleOracle(trigger) {
    toggleMenu("oracleServers", trigger);
}

function toggleMySQL(trigger) {
    toggleMenu("mysqlServers", trigger);
}

function statusMarkup(status, error) {
    if (status === "ONLINE") {
        return '<span class="status-online">● ONLINE</span>';
    }
    if (status === "CHECKING") {
        return '<span class="status-checking">● Checking…</span>';
    }
    if (status === "UNAVAILABLE") {
        return '<span class="status-offline" title="Status check failed">● Check failed</span>';
    }
    var tip = error ? ' title="' + String(error).replace(/"/g, "&quot;") + '"' : "";
    return '<span class="status-offline"' + tip + ">● OFFLINE</span>";
}

function applyOneServerStatus(server) {
    var row = document.querySelector('tr[data-server="' + server.name + '"]');
    if (!row) {
        return;
    }
    row.querySelector(".server-status").innerHTML = statusMarkup(
        server.status,
        server.error
    );
    row.querySelector(".server-edition").textContent = server.edition || "-";
    var versionCell = row.querySelector(".server-version");
    if (server.status !== "ONLINE" && server.error) {
        versionCell.textContent = server.error;
        versionCell.title = server.error;
    } else {
        versionCell.textContent = server.version || "-";
        versionCell.removeAttribute("title");
    }
}

function applyServerStatus(servers) {
    servers.forEach(applyOneServerStatus);
}

function markUnavailable(row) {
    applyOneServerStatus({
        name: row.getAttribute("data-server"),
        status: "UNAVAILABLE",
        edition: "-",
        version: "-",
        error: "",
    });
}

function loadStatusesProgressively() {
    var rows = Array.from(document.querySelectorAll("tr[data-server]"));
    if (!rows.length) {
        return;
    }

    // Probe each server independently so ONLINE rows appear as soon as they respond
    // instead of waiting for the slowest/offline host.
    rows.forEach(function (row) {
        var name = row.getAttribute("data-server");
        if (!name) {
            return;
        }
        if (!row.querySelector(".status-checking")) {
            // Already filled from cache on first paint — still refresh in background.
        } else {
            row.querySelector(".server-status").innerHTML = statusMarkup("CHECKING");
        }

        // refresh=1 bypasses a stale OFFLINE cache after connection fixes.
        var url =
            "/api/dashboard/status?name=" +
            encodeURIComponent(name) +
            "&refresh=1";
        fetch(url)
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("status failed");
                }
                return response.json();
            })
            .then(applyOneServerStatus)
            .catch(function () {
                markUnavailable(row);
            });
    });
}

loadStatusesProgressively();
