/* Appli Prix Bas Malin : enregistre le service worker et propose
 * un bouton « Installer l'appli » sur les téléphones compatibles (Android/Chrome). */
(function () {
  if (!("serviceWorker" in navigator)) return;
  function enregistrer() { navigator.serviceWorker.register("/sw.js").catch(function () {}); }
  if (document.readyState === "complete") enregistrer();
  else window.addEventListener("load", enregistrer);

  var KEY = "pbm-install-masque";
  function masque() {
    try { return localStorage.getItem(KEY) === "1"; } catch (e) { return false; }
  }
  function memoriser() {
    try { localStorage.setItem(KEY, "1"); } catch (e) {}
  }

  var invite = null;
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    invite = e;
    if (masque()) return;
    attendre();
  });

  // N'affiche pas l'invitation par-dessus le bandeau cookies.
  function attendre() {
    if (document.getElementById("pm-cookie-banner") || document.getElementById("pm-cookie-settings")) {
      setTimeout(attendre, 2000);
      return;
    }
    afficher();
  }

  function afficher() {
    if (document.getElementById("pbm-install")) return;
    var box = document.createElement("div");
    box.id = "pbm-install";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Installer l'appli Prix Bas Malin");
    box.style.cssText = "position:fixed;left:12px;right:12px;bottom:84px;z-index:9999;display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:14px;background:#11161f;color:#fff;box-shadow:0 8px 24px rgba(0,0,0,.45);font:600 15px/1.3 system-ui,sans-serif;max-width:480px;margin:0 auto";
    box.innerHTML =
      '<img src="/assets/app/icon-192.png" alt="" width="40" height="40" style="border-radius:10px;flex:none">' +
      '<span style="flex:1">L\'appli Prix Bas Malin sur votre téléphone</span>' +
      '<button type="button" id="pbm-install-ok" style="flex:none;border:0;border-radius:10px;padding:9px 14px;background:#ff741d;color:#fff;font:700 15px system-ui,sans-serif">Installer</button>' +
      '<button type="button" id="pbm-install-non" aria-label="Fermer" style="flex:none;border:0;background:none;color:#aab;font-size:22px;line-height:1;padding:4px">×</button>';
    document.body.appendChild(box);
    document.getElementById("pbm-install-ok").onclick = function () {
      box.remove();
      if (!invite) return;
      invite.prompt();
      invite.userChoice.finally(function () { invite = null; });
    };
    document.getElementById("pbm-install-non").onclick = function () {
      box.remove();
      memoriser();
    };
  }

  window.addEventListener("appinstalled", function () {
    memoriser();
    var b = document.getElementById("pbm-install");
    if (b) b.remove();
  });
})();
