# Ayarı Kaçanlar Episode Atlas

**Website:** https://erentekin1.github.io/Ayari-Kacanlar-Atlas/

A single-page site for browsing every episode of the Turkish endurance sports podcast [Ayarı Kaçanlar](https://ayarikacanlar.buzzsprout.com/1355662) by category, guest, race and recommended song. The site itself is in Turkish. This is an unofficial listener project.

## How it stays up to date

`.github/workflows/update.yml` checks the podcast feed every day. When a new episode is out, it adds the episode to `data/` and publishes the site. The category is an automatic guess, so an issue is opened as a reminder to check it.

The data is validated before every deployment. If something is wrong, the deployment stops and the live site stays as it is.
