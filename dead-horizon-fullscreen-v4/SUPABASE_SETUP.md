# Dead Horizon Auth and cloud saves

Dead Horizon now uses the same Supabase project as Glyph. Players can sign in
with the same email and password in both games. Each site has its own browser
session, so players sign in separately on each site.

The game keeps its own save in `public.dead_horizon_saves`; Glyph continues to
use `public.player_saves`. Both rows are keyed to the same Supabase Auth user
ID and protected by row-level security, so one game cannot overwrite the other
game's save.

## Dashboard setting required

In the shared Supabase project, open **Authentication → URL Configuration** and
add this to **Redirect URLs**:

`https://dead-horizon-tawny.vercel.app/email-confirmed.html`

New-account confirmation emails open `https://dead-horizon-tawny.vercel.app/email-confirmed.html`, which checks the confirmation result and stores the verified Dead Horizon session. Keep Glyph's Site URL as it is; the game passes this page as its explicit email redirect. Add a localhost redirect URL separately if you test sign-up locally.

## Use it

Open the playable game, choose **META**, then **ACCOUNT**. Sign in with the same
account used in Glyph, or create an account. If this device has guest progress,
you can import it when the account has no existing Dead Horizon cloud save.
Cloud saves sync after changes; **SYNC NOW** is available in the Account panel.

The signed-in owner `icezacastergm@gmail.com` also sees an **ADMIN** tab in META, where they can grant 1–1,000,000 Horizon Coins to their own save. The panel can also start a fresh run at wave 1–1,000; it asks before replacing a run in progress.

`config.js` contains only the project's publishable key. Do not put a Supabase
secret or service-role key in the browser.
