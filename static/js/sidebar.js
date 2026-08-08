/* EBSMS collapsible sidebar.
   Persists collapse state across page reloads using browser storage.
   On mobile the sidebar becomes an overlay menu with a backdrop,
   Escape-to-close and edge swipe gestures.
   Also toggles expandable menu groups (submenus). */

(function () {
    "use strict";

    const STORAGE_KEY = "ebsms_sidebar_collapsed";
    const MOBILE_BREAKPOINT = 991.98;

    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggle");
    const mainContent = document.querySelector(".main-content");

    if (!sidebar || !toggleBtn) return;

    const isMobile = function () {
        return window.innerWidth <= MOBILE_BREAKPOINT;
    };

    const syncBodyClass = function () {
        document.body.classList.toggle("sidebar-collapsed", sidebar.classList.contains("collapsed"));
    };

    const openMobile = function () {
        sidebar.classList.add("mobile-open");
        if (backdrop) backdrop.classList.add("show");
        document.body.classList.add("sidebar-open");
    };

    const closeMobile = function () {
        sidebar.classList.remove("mobile-open");
        if (backdrop) backdrop.classList.remove("show");
        document.body.classList.remove("sidebar-open");
    };

    // Restore the previous collapsed state (desktop only).
    if (localStorage.getItem(STORAGE_KEY) === "true" && !isMobile()) {
        sidebar.classList.add("collapsed");
    }
    syncBodyClass();

    toggleBtn.addEventListener("click", function () {
        if (isMobile()) {
            if (sidebar.classList.contains("mobile-open")) {
                closeMobile();
            } else {
                openMobile();
            }
            return;
        }

    // Desktop: toggle collapsed state and persist it.
    const collapsed = sidebar.classList.toggle("collapsed");
    localStorage.setItem(STORAGE_KEY, collapsed ? "true" : "false");
    syncBodyClass();
    if (!collapsed) {
        clearFlyoutStyles();
    }
    closeFlyouts();
});

    // Click the backdrop to close the mobile overlay.
    if (backdrop) {
        backdrop.addEventListener("click", closeMobile);
    }

    // Close the overlay with the Escape key.
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && sidebar.classList.contains("mobile-open")) {
            closeMobile();
        }
    });

    // Edge swipe: swipe in from the left edge to open, swipe left to close.
    let touchStartX = null;
    let touchStartY = null;

    document.addEventListener("touchstart", function (event) {
        touchStartX = event.touches[0].clientX;
        touchStartY = event.touches[0].clientY;
    }, { passive: true });

    document.addEventListener("touchend", function (event) {
        if (touchStartX === null) return;
        const deltaX = event.changedTouches[0].clientX - touchStartX;
        const deltaY = event.changedTouches[0].clientY - touchStartY;
        touchStartX = null;
        touchStartY = null;

        // Ignore vertical scrolls.
        if (Math.abs(deltaY) > Math.abs(deltaX)) return;

        const overlayOpen = sidebar.classList.contains("mobile-open");

        if (overlayOpen && deltaX < -50) {
            // Swipe left to close.
            closeMobile();
        } else if (!overlayOpen && deltaX > 60 && touchStartX < 24) {
            // Swipe in from the left edge to open.
            openMobile();
        }
    }, { passive: true });

    // Toggle expandable menu groups.
    const clearGroupFlyout = function (group) {
        const submenu = group.querySelector(".sidebar-submenu");
        if (submenu) {
            submenu.style.top = "";
            submenu.style.left = "";
            submenu.style.maxHeight = "";
        }
    };

    const clearFlyoutStyles = function () {
        document.querySelectorAll(".sidebar-group").forEach(clearGroupFlyout);
    };

    const closeFlyouts = function () {
        document.querySelectorAll(".sidebar-group.open").forEach(function (group) {
            group.classList.remove("open");
            delete group.dataset.flyoutLocked;
            clearGroupFlyout(group);
        });
    };

    // Desktop collapsed (icons-only) mode only.
    const isCollapsedDesktop = function () {
        return sidebar.classList.contains("collapsed") && !isMobile();
    };

    // The final width of the collapsed sidebar (mirrors the CSS variable).
    const getCollapsedSidebarWidth = function () {
        const raw = getComputedStyle(sidebar).getPropertyValue("--ebsms-sidebar-collapsed-width").trim();
        const parsed = raw ? parseFloat(raw) : NaN;
        return Number.isFinite(parsed) ? parsed : sidebar.offsetWidth;
    };

    // Position a group's flyout submenu next to its icon.
    const positionFlyout = function (group) {
        const toggle = group.querySelector(".sidebar-submenu-toggle");
        const submenu = group.querySelector(".sidebar-submenu");
        if (!toggle || !submenu) return;

        const rect = toggle.getBoundingClientRect();
        const gap = 6;
        const margin = 12;
        const maxHeight = Math.min(480, window.innerHeight - rect.top - margin);
        let top = rect.top;
        if (top + maxHeight > window.innerHeight - margin) {
            top = Math.max(margin, window.innerHeight - margin - maxHeight);
        }

        // Anchor the flyout to the collapsed sidebar's final right edge rather
        // than to the button's live rect: the sidebar animates its width, so
        // measuring mid-transition would place the flyout far to the right.
        submenu.style.left = (getCollapsedSidebarWidth() + gap) + "px";
        submenu.style.top = top + "px";
        submenu.style.maxHeight = maxHeight + "px";
    };

    const openGroup = function (group, lock) {
        const parent = group.parentElement;
        parent.querySelectorAll(".sidebar-group.open").forEach(function (openGroupEl) {
            if (openGroupEl !== group) {
                openGroupEl.classList.remove("open");
                delete openGroupEl.dataset.flyoutLocked;
                clearGroupFlyout(openGroupEl);
            }
        });
        group.classList.add("open");
        if (lock) {
            group.dataset.flyoutLocked = "1";
        } else {
            delete group.dataset.flyoutLocked;
        }
        if (isCollapsedDesktop()) {
            positionFlyout(group);
        }
    };

    const closeGroup = function (group) {
        group.classList.remove("open");
        delete group.dataset.flyoutLocked;
        clearGroupFlyout(group);
    };

    document.querySelectorAll(".sidebar-submenu-toggle").forEach(function (btn) {
        btn.addEventListener("click", function (event) {
            event.preventDefault();
            const group = btn.closest(".sidebar-group");
            if (!group) return;
            if (group.classList.contains("open")) {
                closeGroup(group);
            } else {
                openGroup(group, true);
            }
        });

        // Flyout on hover while the sidebar is collapsed (desktop only).
        if (!isMobile()) {
            btn.closest(".sidebar-group").addEventListener("mouseenter", function () {
                if (isCollapsedDesktop()) {
                    openGroup(group, false);
                }
            });
            btn.closest(".sidebar-group").addEventListener("mouseleave", function () {
                if (isCollapsedDesktop() && !group.dataset.flyoutLocked) {
                    closeGroup(group);
                }
            });
        }
    });

    // Close the mobile overlay when a navigation link is clicked.
    document.querySelectorAll(".sidebar-nav .nav-link").forEach(function (link) {
        link.addEventListener("click", function () {
            if (isMobile()) {
                closeMobile();
            }
        });
    });

    // Reset the overlay state if the viewport is resized back to desktop.
    window.addEventListener("resize", function () {
        if (isCollapsedDesktop()) {
            document.querySelectorAll(".sidebar-group.open").forEach(positionFlyout);
        } else {
            clearFlyoutStyles();
        }
        if (!isMobile()) {
            closeMobile();
        }
    });
})();
