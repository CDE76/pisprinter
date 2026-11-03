/**
 * PiSprinter - Frontend Controller
 * Handles auto-refresh, parsing API response, and updating DOM
 */

const POLLING_INTERVAL_MS = 3000;

function setDot(stepId, colorClass) {
    const dot = document.querySelector(`#${stepId} .step-dot`);
    if (dot) {
        dot.className = `step-dot ${colorClass}`;
    }
}

async function fetchStatus() {
    try {
        const response = await fetch("/api/status");
        if (!response.ok) throw new Error("HTTP error " + response.status);
        const data = await response.json();
        updateUI(data);
    } catch (err) {
        console.error("Erreur lors de la récupération des données :", err);
        const badge = document.getElementById("global-badge");
        if (badge) {
            badge.textContent = "Déconnecté";
            badge.className = "badge badge-off";
        }
    }
}

function updateUI(data) {
    const link = data.link || {};
    const discovery = data.discovery || {};
    const dhcp = data.dhcp || {};
    const cableHealth = data.cable_health || {};
    const reach = data.reachability || {};

    const globalBadge = document.getElementById("global-badge");
    const switchPlaceholder = document.getElementById("switch-placeholder");
    const switchDetails = document.getElementById("switch-details");

    // 1. Physical Link Step
    const linkConnected = link.connected;
    document.getElementById("val-link-state").textContent = linkConnected ? "Connecté (UP)" : "Déconnecté (DOWN)";
    document.getElementById("val-link-state").style.color = linkConnected ? "var(--accent-green)" : "var(--accent-red)";
    
    if (linkConnected && link.speed_mbps) {
        document.getElementById("val-link-speed").textContent = `${link.speed_mbps} Mbps (${link.duplex || "N/A"})`;
    } else {
        document.getElementById("val-link-speed").textContent = "-";
    }

    const valMac = document.getElementById("val-link-mac");
    if (valMac) {
        valMac.textContent = link.mac || "-";
    }

    if (!linkConnected) {
        setDot("step-cable", "dot-gray");
        setDot("step-switch", "dot-gray");
        setDot("step-vlan", "dot-gray");
        setDot("step-dhcp", "dot-gray");
        setDot("step-gateway", "dot-gray");

        globalBadge.textContent = "Câble débranché";
        globalBadge.className = "badge badge-off";

        switchPlaceholder.classList.remove("hidden");
        switchDetails.classList.add("hidden");
        switchPlaceholder.querySelector("p").textContent = "Branchez un câble Ethernet sur eth0...";
        switchPlaceholder.querySelector("small").textContent = "";

        // Reset DHCP fields
        document.getElementById("val-dhcp-ip").textContent = "-";
        document.getElementById("val-dhcp-mask").textContent = "-";
        document.getElementById("val-dhcp-server").textContent = "-";
        document.getElementById("val-dhcp-lease").textContent = "-";
        document.getElementById("val-dhcp-gateway").textContent = "-";
        document.getElementById("val-dhcp-dns").textContent = "-";
        document.getElementById("val-dhcp-domain").textContent = "-";
        const taggedBoxDis = document.getElementById("val-vlans-tagged");
        if (taggedBoxDis) {
            taggedBoxDis.innerHTML = `<span class="text-small" style="color: var(--text-secondary);">-</span>`;
        }
        document.getElementById("badge-dhcp-state").textContent = "DÉCONNECTÉ";
        document.getElementById("badge-dhcp-state").style.background = "#64748b";
        return;
    } else {
        setDot("step-cable", "dot-green");
    }

    // 2. Switch & VLAN Discovery (LLDP/CDP)
    if (discovery.detected) {
        setDot("step-switch", "dot-green");
        
        switchPlaceholder.classList.add("hidden");
        switchDetails.classList.remove("hidden");

        // Protocol
        document.getElementById("discovery-protocol").textContent = discovery.protocol || "LLDP";

        // Switch Name & IP
        document.getElementById("val-switch-name").textContent = discovery.switch_name || "(Nom non diffusé)";
        document.getElementById("val-switch-ip").textContent = discovery.switch_ip || "Non renseignée";
        
        // Port ID & Description
        document.getElementById("val-port-id").textContent = discovery.port_id || "Inconnu";
        document.getElementById("val-port-descr").textContent = discovery.port_descr || "-";

        // VLANs
        if (discovery.vlan_data) {
            document.getElementById("val-vlan-data").textContent = `VLAN ${discovery.vlan_data}`;
            setDot("step-vlan", "dot-green");
        } else {
            document.getElementById("val-vlan-data").textContent = "Natif / Inconnu";
            setDot("step-vlan", "dot-amber");
        }

        if (discovery.vlan_voice) {
            document.getElementById("val-vlan-voice").textContent = `VLAN ${discovery.vlan_voice}`;
        } else {
            document.getElementById("val-vlan-voice").textContent = "Aucun";
        }

        // Tagged VLANs
        const taggedBox = document.getElementById("val-vlans-tagged");
        if (taggedBox) {
            if (discovery.vlans_tagged && discovery.vlans_tagged.length > 0) {
                taggedBox.innerHTML = discovery.vlans_tagged.map(t => `<span class="vlan-tagged">${t}</span>`).join("");
            } else {
                taggedBox.innerHTML = `<span class="text-small" style="color: var(--text-secondary);">Aucun (Port en mode Access non taggué)</span>`;
            }
        }

        // Switch Model / System
        document.getElementById("val-switch-descr").textContent = discovery.switch_descr || "-";

        // PoE
        const boxPoe = document.getElementById("box-poe");
        if (discovery.poe) {
            document.getElementById("val-poe").textContent = discovery.poe;
            boxPoe.classList.remove("hidden");
        } else {
            boxPoe.classList.add("hidden");
        }

    } else {
        setDot("step-switch", "dot-amber");
        setDot("step-vlan", "dot-gray");

        switchPlaceholder.classList.remove("hidden");
        switchDetails.classList.add("hidden");
        switchPlaceholder.querySelector("p").textContent = "Écoute des paquets LLDP/CDP en cours...";
        switchPlaceholder.querySelector("small").textContent = "(Attente d'annonce du switch, jusqu'à ~30s)";
    }

    // 3. Comprehensive DHCP Diagnostics
    const dhcpBadge = document.getElementById("badge-dhcp-state");
    const dhcpDetails = document.getElementById("dhcp-details");

    if (dhcp.obtained && dhcp.ip_address) {
        setDot("step-dhcp", "dot-green");
        dhcpBadge.textContent = "BAIL OBTENU";
        dhcpBadge.style.background = "var(--accent-green)";

        document.getElementById("val-dhcp-ip").textContent = dhcp.ip_address;
        document.getElementById("val-dhcp-mask").textContent = dhcp.subnet_mask || "-";
        document.getElementById("val-dhcp-server").textContent = dhcp.server_ip || "Non spécifié";
        document.getElementById("val-dhcp-lease").textContent = dhcp.lease_time_human || "-";

        // Gateway & reachability
        if (dhcp.gateway) {
            const gwStatus = reach.gateway_ping ? " (Ping OK)" : " (Échec ping)";
            document.getElementById("val-dhcp-gateway").textContent = `${dhcp.gateway}${gwStatus}`;
            document.getElementById("val-dhcp-gateway").style.color = reach.gateway_ping ? "var(--accent-green)" : "var(--accent-amber)";
            setDot("step-gateway", reach.gateway_ping ? "dot-green" : "dot-amber");
        } else {
            document.getElementById("val-dhcp-gateway").textContent = "-";
            document.getElementById("val-dhcp-gateway").style.color = "var(--text-primary)";
            setDot("step-gateway", "dot-gray");
        }

        // DNS Servers
        if (dhcp.dns_servers && dhcp.dns_servers.length > 0) {
            document.getElementById("val-dhcp-dns").textContent = dhcp.dns_servers.join(", ");
        } else {
            document.getElementById("val-dhcp-dns").textContent = "-";
        }

        // Domain name
        const boxDomain = document.getElementById("box-dhcp-domain");
        if (dhcp.domain) {
            document.getElementById("val-dhcp-domain").textContent = dhcp.domain;
            boxDomain.classList.remove("hidden");
        } else {
            boxDomain.classList.add("hidden");
        }

    } else {
        setDot("step-dhcp", "dot-amber");
        setDot("step-gateway", "dot-gray");
        dhcpBadge.textContent = "EN ATTENTE";
        dhcpBadge.style.background = "var(--accent-amber)";

        document.getElementById("val-dhcp-ip").textContent = "En attente DHCP...";
        document.getElementById("val-dhcp-mask").textContent = "-";
        document.getElementById("val-dhcp-server").textContent = "-";
        document.getElementById("val-dhcp-lease").textContent = "-";
        document.getElementById("val-dhcp-gateway").textContent = "-";
        document.getElementById("val-dhcp-dns").textContent = "-";
        document.getElementById("val-dhcp-domain").textContent = "-";
    }

    // 4. Cable Health Info
    if (cableHealth.status) {
        document.getElementById("val-cable-status").textContent = cableHealth.status_label || "Câble sain";
        document.getElementById("val-crc-errors").textContent = cableHealth.crc_errors ?? 0;
        document.getElementById("val-frame-errors").textContent = cableHealth.frame_errors ?? 0;
        document.getElementById("val-cable-length").textContent = cableHealth.length_est || "Non mesurable";

        const badgeHealth = document.getElementById("badge-cable-health");
        if (cableHealth.status === "OK") {
            badgeHealth.textContent = "SAIN";
            badgeHealth.style.background = "var(--accent-green)";
        } else {
            badgeHealth.textContent = "ATTENTION";
            badgeHealth.style.background = "var(--accent-amber)";
        }
    }

    // Global Badge
    if (discovery.detected && dhcp.ip_address) {
        globalBadge.textContent = "Test réussi";
        globalBadge.className = "badge badge-ok";
    } else {
        globalBadge.textContent = "Analyse...";
        globalBadge.className = "badge badge-waiting";
    }

    // Update timestamp
    const now = new Date();
    document.getElementById("last-update").textContent = now.toLocaleTimeString();
}

// Auto-poll loop
let pollTimer = setInterval(fetchStatus, POLLING_INTERVAL_MS);

// Manual refresh
document.getElementById("btn-refresh").addEventListener("click", () => {
    fetchStatus();
});

// Shutdown Modal & Logic
const modal = document.getElementById("shutdown-modal");
const shutdownScreen = document.getElementById("shutdown-screen");
const btnShutdown = document.getElementById("btn-shutdown");
const btnCancel = document.getElementById("btn-cancel-shutdown");
const btnConfirm = document.getElementById("btn-confirm-shutdown");

if (btnShutdown) {
    btnShutdown.addEventListener("click", () => {
        modal.classList.remove("hidden");
    });
}

if (btnCancel) {
    btnCancel.addEventListener("click", () => {
        modal.classList.add("hidden");
    });
}

if (btnConfirm) {
    btnConfirm.addEventListener("click", async () => {
        modal.classList.add("hidden");
        shutdownScreen.classList.remove("hidden");
        
        // Stop background polling so we don't trigger failed fetches
        clearInterval(pollTimer);
        
        try {
            await fetch("/api/shutdown", { method: "POST" });
        } catch (e) {
            console.log("Appel shutdown envoyé, perte attendue de la connexion réseau :", e);
        }
    });
}

// Initial trigger
fetchStatus();
