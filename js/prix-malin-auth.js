import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const SUPABASE_URL = "https://eulzthypxffmfpaqzqld.supabase.co";
const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_hftSFEGcujYAWgPpMt_MrQ_JrKOO1oR";
const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY);

const style = document.createElement("style");
style.textContent = `
.pm-auth-overlay{position:fixed;inset:0;z-index:15000;background:#111827aa;display:none;align-items:flex-end;justify-content:center;padding:0}
.pm-auth-overlay.open{display:flex}
.pm-auth-panel{width:100%;max-width:520px;max-height:90vh;overflow:auto;background:#fff;border-radius:22px 22px 0 0;padding:22px 18px max(22px,env(safe-area-inset-bottom));font-family:system-ui,sans-serif;color:#202632}
.pm-auth-panel h2{margin:0 0 8px;font-size:24px}.pm-auth-panel p{font-size:13px;line-height:1.5;color:#667085}
.pm-auth-panel label{display:block;font-size:12px;font-weight:700;margin:12px 0 5px}
.pm-auth-panel input{width:100%;min-height:44px;border:1px solid #d8dce3;border-radius:10px;padding:10px;font:inherit}
.pm-auth-actions{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}
.pm-auth-actions button{border:0;border-radius:10px;padding:11px 14px;font-weight:800;cursor:pointer}
.pm-auth-primary{background:#ff5a1f;color:white}.pm-auth-secondary{background:#f1f2f5;color:#242936}
.pm-auth-message{min-height:20px;margin-top:10px;font-size:12px;color:#b54708}.pm-auth-close{float:right;border:0;border-radius:50%;width:36px;height:36px;font-size:22px;background:#f0f1f4}
@media(min-width:600px){.pm-auth-overlay{align-items:center;padding:18px}.pm-auth-panel{border-radius:22px;padding:24px}}
`;
document.head.append(style);

const overlay = document.createElement("div");
overlay.className = "pm-auth-overlay";
overlay.innerHTML = `<section class="pm-auth-panel" role="dialog" aria-modal="true" aria-labelledby="pmAuthTitle">
<button class="pm-auth-close" type="button" aria-label="Fermer">×</button>
<h2 id="pmAuthTitle">Mon espace Prix Bas Malin</h2>
<p id="pmAuthIntro">Crée ton compte gratuit pour retrouver tes produits favoris.</p>
<form id="pmAuthForm">
<label for="pmAuthEmail">Adresse e-mail</label><input id="pmAuthEmail" type="email" autocomplete="email" required>
<label for="pmAuthPassword">Mot de passe</label><input id="pmAuthPassword" type="password" minlength="8" autocomplete="current-password" required>
<div class="pm-auth-actions"><button class="pm-auth-primary" type="submit" id="pmAuthSubmit">Se connecter</button><button class="pm-auth-secondary" type="button" id="pmAuthSignup">Créer un compte</button></div>
</form>
<div class="pm-auth-actions"><button class="pm-auth-secondary" type="button" id="pmAuthReset">Mot de passe oublié</button><button class="pm-auth-secondary" type="button" id="pmAuthLogout" hidden>Se déconnecter</button></div>
<div class="pm-auth-message" id="pmAuthMessage" role="status" aria-live="polite"></div>
</section>`;
document.body.append(overlay);
const $ = id => document.getElementById(id);
const authForm = $("pmAuthForm");
let mode = "signin";
function message(text, error = false) {
  $("pmAuthMessage").textContent = text;
  $("pmAuthMessage").style.color = error ? "#b42318" : "#167a3b";
}
function openAuth() { overlay.classList.add("open"); document.body.style.overflow = "hidden"; refreshAuthUI(); }
function closeAuth() { overlay.classList.remove("open"); document.body.style.overflow = ""; }
async function refreshAuthUI() {
  const { data: { session } } = await supabase.auth.getSession();
  $("pmAuthLogout").hidden = !session;
  $("pmAuthSignup").hidden = !!session;
  $("pmAuthSubmit").hidden = !!session;
  $("pmAuthReset").hidden = !!session;
  $("pmAuthIntro").textContent = session ? `Connecté : ${session.user.email}.` : "Crée ton compte gratuit pour retrouver tes produits favoris.";
  $("pmAuthTitle").textContent = session ? "Mon espace Prix Bas Malin" : "Mon espace Prix Bas Malin";
  if (session) {
    authForm.hidden = true;
    $("pmAuthIntro").textContent = `Connecté : ${session.user.email}.`;
  } else {
    authForm.hidden = false;
  }
}
overlay.querySelector(".pm-auth-close").addEventListener("click", closeAuth);
overlay.addEventListener("click", e => { if (e.target === overlay) closeAuth(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeAuth(); });

authForm.addEventListener("submit", async e => {
  e.preventDefault();
  const email = $("pmAuthEmail").value.trim();
  const password = $("pmAuthPassword").value;
  $("pmAuthSubmit").disabled = true;
  try {
    const result = mode === "signup"
      ? await supabase.auth.signUp({ email, password, options: { emailRedirectTo: window.location.origin } })
      : await supabase.auth.signInWithPassword({ email, password });
    if (result.error) throw result.error;
    if (mode === "signup" && !result.data.session) {
      message("Compte demandé. Vérifie ta boîte mail pour confirmer l’adresse avant de te connecter.");
    } else {
      message(mode === "signup" ? "Compte créé et connecté." : "Connexion réussie.");
      await refreshAuthUI();
    }
  } catch (err) {
    message(err.message || "Connexion impossible. Réessaie.", true);
  } finally {
    $("pmAuthSubmit").disabled = false;
  }
});
$("pmAuthSignup").addEventListener("click", async () => {
  mode = "signup"; $("pmAuthSubmit").textContent = "Créer mon compte";
  $("pmAuthPassword").autocomplete = "new-password";
  authForm.requestSubmit();
});
$("pmAuthReset").addEventListener("click", async () => {
  const email = $("pmAuthEmail").value.trim();
  if (!email) return message("Saisis ton adresse e-mail pour recevoir le lien de réinitialisation.", true);
  const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin });
  message(error ? error.message : "Si cette adresse correspond à un compte, un e-mail de réinitialisation va être envoyé.", !!error);
});
$("pmAuthLogout").addEventListener("click", async () => {
  const { error } = await supabase.auth.signOut();
  if (error) return message(error.message, true);
  message("Tu es déconnecté.");
  await refreshAuthUI();
});
$("pmAuthSubmit").addEventListener("click", () => { mode = "signin"; $("pmAuthSubmit").textContent = "Se connecter"; });

document.addEventListener("click", e => {
  const account = e.target.closest('[data-nav="account"], [data-pm-nav="account"]');
  if (account) { e.preventDefault(); e.stopImmediatePropagation(); openAuth(); return; }
}, true);
supabase.auth.onAuthStateChange(() => { refreshAuthUI(); });
refreshAuthUI().catch(() => {});
