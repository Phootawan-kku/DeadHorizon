/* Dead Horizon account and cloud-save integration.
   The playable build remains available to guests. Authenticated meta saves are
   namespaced by Supabase user ID and synced to dead_horizon_saves. */
(function () {
  'use strict';

  var CFG = window.DEAD_HORIZON_SUPABASE || {};
  var configured = !!(CFG.url && CFG.publishableKey);
  var AUTH_KEY = 'dead_horizon_auth_session';
  var META_KEY = 'deadHorizonMetaV5';
  var IMPORT_PENDING = 'dh_import_guest_pending';
  var IMPORTED_PREFIX = 'dh_guest_imported_';
  var SYNC_PREFIX = 'dh_meta_sync_';
  var DIRTY_PREFIX = 'dh_meta_dirty_';
  var USER_PREFIX = 'dh_user_';
  var ls = window.localStorage;
  var rawGet = Storage.prototype.getItem;
  var rawSet = Storage.prototype.setItem;
  var rawRemove = Storage.prototype.removeItem;

  function getRaw(key) {
    try { return rawGet.call(ls, key); } catch (_) { return null; }
  }
  function setRaw(key, value) {
    try { rawSet.call(ls, key, value); } catch (_) {}
  }
  function removeRaw(key) {
    try { rawRemove.call(ls, key); } catch (_) {}
  }
  function storedUser() {
    try {
      var session = JSON.parse(getRaw(AUTH_KEY));
      return session && session.user && session.user.id ? session.user : null;
    } catch (_) { return null; }
  }

  var user = storedUser();
  var prefix = user ? USER_PREFIX + user.id + '__' : '';
  var client = null;
  var pushTimer = null;
  var status = 'idle';
  var domReady = false;
  var bootstrapStarted = false;
  var acting = false;
  var authMode = 'login';
  var accountBody = null;
  var accountOverlay = null;
  var accountButton = null;

  function userKey() { return prefix + META_KEY; }
  function mappedKey(key) { return key === META_KEY && prefix ? prefix + key : key; }
  function setUser(next) {
    user = next && next.id ? next : null;
    prefix = user ? USER_PREFIX + user.id + '__' : '';
  }

  // Keep settings and other app storage device-local; only the persistent meta save
  // is isolated per account.
  Storage.prototype.getItem = function (key) {
    return this === ls ? rawGet.call(this, mappedKey(key)) : rawGet.call(this, key);
  };
  Storage.prototype.setItem = function (key, value) {
    var result = this === ls
      ? rawSet.call(this, mappedKey(key), value)
      : rawSet.call(this, key, value);
    if (this === ls && key === META_KEY && user) {
      setRaw(DIRTY_PREFIX + user.id, String(Date.now()));
      schedulePush();
    }
    return result;
  };
  Storage.prototype.removeItem = function (key) {
    return this === ls
      ? rawRemove.call(this, mappedKey(key))
      : rawRemove.call(this, key);
  };

  if (configured && window.supabase && window.supabase.createClient) {
    try {
      client = window.supabase.createClient(CFG.url, CFG.publishableKey, {
        auth: {
          storageKey: AUTH_KEY,
          persistSession: true,
          autoRefreshToken: true,
          detectSessionInUrl: true
        }
      });
    } catch (_) { client = null; }
  }

  function statusText() {
    if (!user) return 'Guest progress stays on this device.';
    if (status === 'syncing') return 'Syncing save…';
    if (status === 'synced') return 'Save synced to your account.';
    if (status === 'offline') return 'Offline — save will sync when you reconnect.';
    return 'Account connected. Your progress will sync to the cloud.';
  }
  function setStatus(next) {
    status = next;
    var el = document.getElementById('dh-cloud-status');
    if (el) el.textContent = statusText();
  }
  function localData() {
    if (!user) return null;
    try {
      var raw = getRaw(userKey());
      if (!raw) return null;
      var meta = JSON.parse(raw);
      return meta && typeof meta === 'object' ? { meta: meta } : null;
    } catch (_) { return null; }
  }
  function schedulePush() {
    if (!client || !user) return;
    clearTimeout(pushTimer);
    pushTimer = setTimeout(function () { push(); }, 1500);
  }
  function push() {
    if (!client || !user) return Promise.resolve(false);
    clearTimeout(pushTimer);
    pushTimer = null;
    var data = localData();
    if (!data) return Promise.resolve(false);
    var currentUserId = user.id;
    setStatus('syncing');
    return client.from('dead_horizon_saves')
      .upsert({ user_id: currentUserId, data: data, updated_at: new Date().toISOString() })
      .select('updated_at').single()
      .then(function (result) {
        if (result.error) throw result.error;
        setRaw(SYNC_PREFIX + currentUserId, result.data.updated_at);
        removeRaw(DIRTY_PREFIX + currentUserId);
        setStatus('synced');
        return true;
      })
      .catch(function () {
        setRaw(DIRTY_PREFIX + currentUserId, String(Date.now()));
        setStatus('offline');
        return false;
      });
  }

  function bootstrap() {
    if (!client || !user) return;
    var currentUserId = user.id;
    setStatus('syncing');
    client.from('dead_horizon_saves').select('data, updated_at')
      .eq('user_id', currentUserId).maybeSingle()
      .then(function (result) {
        if (result.error) throw result.error;
        var row = result.data;
        var lastSync = getRaw(SYNC_PREFIX + currentUserId);
        var dirtyAt = Number(getRaw(DIRTY_PREFIX + currentUserId) || 0);

        if (row && row.data && row.data.meta && typeof row.data.meta === 'object') {
          var cloudAt = Date.parse(row.updated_at) || 0;
          if (dirtyAt && dirtyAt > cloudAt) {
            removeRaw(IMPORT_PENDING);
            return push();
          }
          var cloudNewer = !lastSync || cloudAt > (Date.parse(lastSync) || 0);
          if (cloudNewer) {
            var before = getRaw(userKey());
            var cloudSave = JSON.stringify(row.data.meta);
            setRaw(userKey(), cloudSave);
            setRaw(SYNC_PREFIX + currentUserId, row.updated_at);
            removeRaw(DIRTY_PREFIX + currentUserId);
            removeRaw(IMPORT_PENDING);
            if (cloudSave !== before) {
              window.location.reload();
              return;
            }
            setStatus('synced');
          } else if (dirtyAt) {
            return push();
          } else {
            removeRaw(IMPORT_PENDING);
            setStatus('synced');
          }
          return;
        }

        // On first use, optionally bring this device's guest progress into the
        // account. Existing cloud saves always take precedence.
        var localSave = getRaw(userKey());
        var guestSave = getRaw(META_KEY);
        if (!localSave && getRaw(IMPORT_PENDING) === '1' && guestSave &&
            !getRaw(IMPORTED_PREFIX + currentUserId)) {
          setRaw(userKey(), guestSave);
          setRaw(IMPORTED_PREFIX + currentUserId, '1');
          setRaw(DIRTY_PREFIX + currentUserId, String(Date.now()));
          removeRaw(IMPORT_PENDING);
          return push().then(function (saved) {
            if (saved) window.location.reload();
          });
        }
        removeRaw(IMPORT_PENDING);
        if (localSave || localData()) return push();
        setStatus('idle');
      })
      .catch(function () { setStatus('offline'); });
  }

  function startBootstrap() {
    if (!domReady || bootstrapStarted || !client || !user) return;
    bootstrapStarted = true;
    bootstrap();
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }
  function errorText(error) {
    var message = error && error.message ? error.message : 'Something went wrong.';
    if (/invalid login/i.test(message)) return 'Email or password is incorrect.';
    if (/email not confirmed/i.test(message)) return 'Confirm your email, then sign in.';
    if (/already registered|already been registered/i.test(message)) return 'That email already has an account. Choose Log in.';
    if (/rate limit/i.test(message)) return 'Too many attempts. Wait a moment and try again.';
    if (/redirect.*(allow|url)|url.*not allowed/i.test(message)) {
      return 'Add this site under Supabase Authentication → URL Configuration → Redirect URLs.';
    }
    if (/fetch|network/i.test(message)) return 'Could not reach Supabase. Check your connection.';
    return message;
  }
  function hasGuestSave() { return !!getRaw(META_KEY); }
  function setImportPending(checked) {
    if (checked && hasGuestSave()) setRaw(IMPORT_PENDING, '1');
    else removeRaw(IMPORT_PENDING);
  }

  function renderAccount(message) {
    if (!accountBody) return;
    if (!configured || !client) {
      accountBody.innerHTML = '<p class="dh-auth-error">Supabase is not configured. Check config.js and reload.</p>';
      return;
    }
    if (user) {
      var email = escapeHtml(user.email || 'Signed-in player');
      accountBody.innerHTML =
        '<div class="dh-account-user"><div class="dh-account-avatar">' +
        escapeHtml((user.email || 'D').charAt(0).toUpperCase()) +
        '</div><div><b>' + email + '</b><small>Dead Horizon account</small></div></div>' +
        '<p class="dh-cloud-status" id="dh-cloud-status">' + escapeHtml(statusText()) + '</p>' +
        (message ? '<p class="dh-auth-message">' + escapeHtml(message) + '</p>' : '') +
        '<div class="dh-auth-actions"><button type="button" id="dh-sync-now">SYNC NOW</button>' +
        '<button type="button" id="dh-sign-out">SIGN OUT</button></div>';
      return;
    }
    var guestOption = hasGuestSave()
      ? '<label class="dh-auth-import"><input id="dh-import-guest" type="checkbox" checked><span>Import this device’s Dead Horizon progress if this account has no cloud save</span></label>'
      : '';
    accountBody.innerHTML =
      '<p class="dh-auth-intro">Use the same email and password as Glyph. Game saves stay separate.</p>' +
      '<div class="dh-auth-tabs"><button type="button" data-dh-mode="login" class="' +
      (authMode === 'login' ? 'active' : '') + '">LOG IN</button><button type="button" data-dh-mode="signup" class="' +
      (authMode === 'signup' ? 'active' : '') + '">CREATE ACCOUNT</button></div>' +
      '<form id="dh-auth-form" autocomplete="on">' +
      (authMode === 'signup' ? '<label>Display name <span>(optional)</span><input id="dh-auth-name" maxlength="16" autocomplete="nickname"></label>' : '') +
      '<label>Email<input id="dh-auth-email" type="email" autocomplete="email" required></label>' +
      '<label>Password<input id="dh-auth-password" type="password" autocomplete="' +
      (authMode === 'signup' ? 'new-password' : 'current-password') + '" required></label>' +
      guestOption +
      '<p class="dh-auth-error" id="dh-auth-error" role="alert">' + escapeHtml(message || '') + '</p>' +
      '<button class="dh-auth-submit" id="dh-auth-submit" type="submit">' +
      (authMode === 'signup' ? 'CREATE ACCOUNT' : 'LOG IN') + '</button></form>';
  }

  function initUI() {
    var gameShell = document.getElementById('game-shell') || document.body;
    var metaHead = document.querySelector('.meta-head');
    accountButton = document.createElement('button');
    accountButton.type = 'button';
    accountButton.id = 'dh-account-open';
    accountButton.className = 'meta-tab dh-account-open';
    accountButton.textContent = 'ACCOUNT';
    accountButton.setAttribute('aria-label', 'Open Dead Horizon account');
    accountButton.title = user ? ('Signed in as ' + (user.email || 'player')) : 'Sign in to sync your progress';
    if (metaHead) metaHead.appendChild(accountButton);

    accountOverlay = document.createElement('div');
    accountOverlay.className = 'dh-auth-overlay';
    accountOverlay.id = 'dh-auth-overlay';
    accountOverlay.hidden = true;
    accountOverlay.innerHTML =
      '<section class="dh-auth-card" role="dialog" aria-modal="true" aria-labelledby="dh-auth-title">' +
      '<header><div><h2 id="dh-auth-title">PLAYER ACCOUNT</h2><p>Progress follows your account.</p></div>' +
      '<button type="button" class="dh-auth-close" aria-label="Close account">×</button></header>' +
      '<div id="dh-auth-body"></div></section>';
    gameShell.appendChild(accountOverlay);
    accountBody = document.getElementById('dh-auth-body');
    renderAccount();

    accountButton.addEventListener('click', function () {
      accountOverlay.hidden = false;
      renderAccount();
      var emailInput = document.getElementById('dh-auth-email');
      if (emailInput) setTimeout(function () { emailInput.focus(); }, 30);
    });
    accountOverlay.addEventListener('click', function (event) {
      if (event.target === accountOverlay || event.target.closest('.dh-auth-close')) accountOverlay.hidden = true;
      var modeButton = event.target.closest('[data-dh-mode]');
      if (modeButton) {
        authMode = modeButton.dataset.dhMode;
        renderAccount();
      }
      var syncButton = event.target.closest('#dh-sync-now');
      if (syncButton) {
        syncButton.disabled = true;
        push().then(function (saved) {
          renderAccount(saved ? 'Save synced.' : 'No saved progress to sync yet.');
        });
      }
      var signOutButton = event.target.closest('#dh-sign-out');
      if (signOutButton) {
        signOutButton.disabled = true;
        var flush = getRaw(DIRTY_PREFIX + (user && user.id)) ? push() : Promise.resolve(true);
        flush.then(function (saved) {
          if (!saved && user && getRaw(DIRTY_PREFIX + user.id)) {
            renderAccount('Your save could not sync. Reconnect and try again before signing out.');
            return;
          }
          acting = true;
          client.auth.signOut().then(function (result) {
            if (result.error) throw result.error;
            window.location.reload();
          }).catch(function (error) {
            acting = false;
            renderAccount(errorText(error));
          });
        });
      }
    });
    accountBody.addEventListener('submit', function (event) {
      if (event.target.id !== 'dh-auth-form') return;
      event.preventDefault();
      var email = document.getElementById('dh-auth-email').value.trim();
      var password = document.getElementById('dh-auth-password').value;
      var importBox = document.getElementById('dh-import-guest');
      var importGuest = !!(importBox && importBox.checked);
      var errorBox = document.getElementById('dh-auth-error');
      var submit = document.getElementById('dh-auth-submit');
      if (!email || !password) { errorBox.textContent = 'Enter your email and password.'; return; }
      if (authMode === 'signup' && password.length < 6) {
        errorBox.textContent = 'Use a password with at least 6 characters.';
        return;
      }
      setImportPending(importGuest);
      errorBox.textContent = '';
      submit.disabled = true;
      acting = true;
      var action;
      if (authMode === 'signup') {
        var nameInput = document.getElementById('dh-auth-name');
        var metadata = {};
        if (nameInput && nameInput.value.trim()) metadata.username = nameInput.value.trim();
        action = client.auth.signUp({
          email: email,
          password: password,
          options: {
            data: metadata,
            emailRedirectTo: window.location.origin + window.location.pathname
          }
        }).then(function (result) {
          if (result.error) throw result.error;
          if (!result.data.session) {
            acting = false;
            authMode = 'login';
            renderAccount('Check your email to confirm the account, then log in here.');
            return;
          }
          window.location.reload();
        });
      } else {
        action = client.auth.signInWithPassword({ email: email, password: password })
          .then(function (result) {
            if (result.error) throw result.error;
            window.location.reload();
          });
      }
      action.catch(function (error) {
        acting = false;
        removeRaw(IMPORT_PENDING);
        submit.disabled = false;
        errorBox.textContent = errorText(error);
      });
    });
  }

  if (client) {
    client.auth.onAuthStateChange(function (event, session) {
      var nextUser = session && session.user ? session.user : null;
      var oldId = user && user.id;
      var nextId = nextUser && nextUser.id;
      if (event === 'INITIAL_SESSION') {
        setUser(nextUser);
        if (oldId !== nextId) {
          window.location.reload();
          return;
        }
        startBootstrap();
        return;
      }
      if (event === 'SIGNED_IN' && nextId && nextId !== oldId) {
        setUser(nextUser);
        if (!acting) window.location.reload();
      } else if (event === 'SIGNED_OUT' && oldId) {
        setUser(null);
        if (!acting) window.location.reload();
      }
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    domReady = true;
    initUI();
    startBootstrap();
  });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden && pushTimer) push();
  });
  window.addEventListener('pagehide', function () {
    if (pushTimer) push();
  });
  window.addEventListener('online', function () {
    if (user && getRaw(DIRTY_PREFIX + user.id)) push();
  });

  window.DeadHorizonAuth = {
    user: function () { return user; },
    syncNow: push
  };
})();
