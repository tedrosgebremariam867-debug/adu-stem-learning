import { createClient } from "https://esm.sh/@supabase/supabase-js@2";
import { SUPABASE_URL, SUPABASE_ANON_KEY } from "./config.js";

const configured = SUPABASE_URL.startsWith("https://") &&
  !SUPABASE_URL.includes("PASTE_") &&
  SUPABASE_ANON_KEY.length > 20 &&
  !SUPABASE_ANON_KEY.includes("PASTE_");
const supabase = configured ? createClient(SUPABASE_URL, SUPABASE_ANON_KEY) : null;

const loginForm = document.querySelector("#login-form");
const signupForm = document.querySelector("#signup-form");
const dashboard = document.querySelector("#dashboard");
const notice = document.querySelector("#notice");
const loginTab = document.querySelector("#login-tab");
const signupTab = document.querySelector("#signup-tab");

function message(text, type = "success") {
  notice.textContent = text;
  notice.className = `notice show ${type}`;
}
function clearMessage() { notice.textContent = ""; notice.className = "notice"; }
function showTab(which) {
  clearMessage();
  const login = which === "login";
  loginForm.hidden = !login;
  signupForm.hidden = login;
  dashboard.hidden = true;
  loginTab.classList.toggle("active", login);
  signupTab.classList.toggle("active", !login);
}
function showDashboard(user, role) {
  loginForm.hidden = true; signupForm.hidden = true; dashboard.hidden = false;
  document.querySelector(".tabs").hidden = true;
  document.querySelector("#welcome-title").textContent =
    role === "admin" ? "Administrator portal" : role === "teacher" ? "Teacher portal" : "Student portal";
  document.querySelector("#welcome-text").textContent = `Signed in as ${user.email}. Your ${role} account is active. Portal learning features can be connected next.`;
}
function requireConfig() {
  if (!configured) {
    message("Setup is not finished yet. A parent/guardian or school administrator must connect the school's Supabase project using the setup guide before accounts can work.", "error");
    return false;
  }
  return true;
}

loginTab.addEventListener("click", () => showTab("login"));
signupTab.addEventListener("click", () => showTab("signup"));

signupForm.addEventListener("submit", async (event) => {
  event.preventDefault(); clearMessage();
  if (!requireConfig()) return;
  const name = document.querySelector("#signup-name").value.trim();
  const grade = document.querySelector("#signup-grade").value;
  const email = document.querySelector("#signup-email").value.trim();
  const password = document.querySelector("#signup-password").value;
  if (password.length < 8) return message("Use a password with at least 8 characters.", "error");
  const { error } = await supabase.auth.signUp({
    email, password,
    options: { data: { full_name: name, grade } }
  });
  if (error) return message(error.message, "error");
  signupForm.reset();
  message("Account request submitted. Check your email for a confirmation message. Student accounts are created with the student role.", "success");
  showTab("login");
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault(); clearMessage();
  if (!requireConfig()) return;
  const roleWanted = document.querySelector("#login-role").value;
  const email = document.querySelector("#login-email").value.trim();
  const password = document.querySelector("#login-password").value;
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) return message(error.message, "error");
  const { data: profile, error: profileError } = await supabase
    .from("profiles").select("role, full_name, grade").eq("id", data.user.id).single();
  if (profileError || !profile) {
    await supabase.auth.signOut();
    return message("Your account profile is not ready. Contact the school administrator.", "error");
  }
  if (profile.role !== roleWanted) {
    await supabase.auth.signOut();
    return message("The selected account type does not match this account. Please choose the correct role.", "error");
  }
  showDashboard(data.user, profile.role);
});

document.querySelector("#reset-password").addEventListener("click", async () => {
  clearMessage();
  if (!requireConfig()) return;
  const email = document.querySelector("#login-email").value.trim();
  if (!email) return message("Enter your email address first, then choose Forgot password.", "error");
  const { error } = await supabase.auth.resetPasswordForEmail(email, {
    redirectTo: window.location.origin
  });
  if (error) return message(error.message, "error");
  message("If that email belongs to an account, a password-reset message will be sent.", "success");
});

document.querySelector("#logout-button").addEventListener("click", async () => {
  if (supabase) await supabase.auth.signOut();
  document.querySelector(".tabs").hidden = false;
  document.querySelector("#login-password").value = "";
  showTab("login");
  message("You have logged out.", "success");
});

if (!configured) {
  message("The website design is ready. Login and sign-up will work after the secure database setup is completed.", "error");
} else {
  supabase.auth.getSession().then(({ data }) => {
    if (data.session) {
      supabase.from("profiles").select("role").eq("id", data.session.user.id).single()
        .then(({ data: p }) => { if (p) showDashboard(data.session.user, p.role); });
    }
  });
}
