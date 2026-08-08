/* EBSMS global JavaScript entry point.
   Initializes Bootstrap tooltips and shared behaviors. */

document.addEventListener("DOMContentLoaded", function () {
    // Initialize all Bootstrap tooltips.
    // In icons-only (collapsed) mode, sidebar tooltips appear to the right of the buttons.
    var sidebar = document.getElementById("appSidebar");
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.forEach(function (trigger) {
        var options = {};
        if (sidebar && sidebar.contains(trigger)) {
            options.placement = function () {
                var collapsed = sidebar.classList.contains("collapsed") && window.innerWidth > 991.98;
                return collapsed ? "right" : "top";
            };
        }
        new bootstrap.Tooltip(trigger, options);
    });

    // Mark a notification as read when the user opens its target link.
    document.querySelectorAll('[data-mark-read="1"]').forEach(function (link) {
        link.addEventListener("click", function () {
            var csrf = document.querySelector('[name="csrfmiddlewaretoken"]');
            fetch(link.dataset.markReadUrl || "", {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-CSRFToken": csrf ? csrf.value : "",
                },
                body: "next=" + encodeURIComponent(window.location.pathname),
            }).catch(function () {});
        });
    });
});

function animateCount(el) {
    if (!el.dataset.count || el.dataset.counted) return;
    el.dataset.counted = "1";

    var raw = String(el.dataset.count).trim();
    var match = raw.match(/^(.*?)([\d,]*\.?\d+)(.*)$/);
    var prefix = "", suffix = "", num = raw;
    if (match) {
        prefix = match[1];
        num = match[2].replace(/,/g, "");
        suffix = match[3];
    }

    var target = parseFloat(num);
    if (isNaN(target)) {
        el.textContent = raw;
        return;
    }

    var decimals = (String(num).split(".")[1] || "").length;
    var duration = 1100;
    var start = null;

    function format(value) {
        var fixed = decimals > 0 ? value.toFixed(decimals) : Math.round(value).toLocaleString();
        return prefix + fixed + suffix;
    }

    function step(timestamp) {
        if (!start) start = timestamp;
        var progress = Math.min((timestamp - start) / duration, 1);
        var eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = format(target * eased);
        if (progress < 1) {
            requestAnimationFrame(step);
        } else {
            el.textContent = format(target);
        }
    }

    requestAnimationFrame(step);
}

function initScrollEffects() {
    var revealEls = document.querySelectorAll(".reveal");
    var statValues = document.querySelectorAll(".stat-value[data-count]");

    if ("IntersectionObserver" in window) {
        var observer = new IntersectionObserver(function (entries, obs) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                var el = entry.target;
                if (el.classList.contains("reveal")) {
                    var delay = parseInt(el.dataset.revealDelay || "0", 10) || 0;
                    setTimeout(function () {
                        el.classList.add("is-visible");
                        el.querySelectorAll(".stat-value[data-count]").forEach(animateCount);
                    }, delay);
                } else if (el.classList.contains("stat-value")) {
                    animateCount(el);
                }
                obs.unobserve(el);
            });
        }, { threshold: 0.15 });

        revealEls.forEach(function (el) { observer.observe(el); });
        statValues.forEach(function (el) { observer.observe(el); });
    } else {
        revealEls.forEach(function (el) { el.classList.add("is-visible"); });
        statValues.forEach(animateCount);
    }
}

document.addEventListener("DOMContentLoaded", initScrollEffects);
