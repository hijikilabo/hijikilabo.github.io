(() => {
  'use strict';
  const storageKey = 'kanlog_appearance';
  const palettes = {
    forest: { icon: './icon-forest.png', browserColor: '#004834' },
    linen: { icon: './icon-linen.png', browserColor: '#f4f0ec' }
  };
  const themeSwitch = document.getElementById('themeSwitch');
  const controls = [...document.querySelectorAll('[data-app-theme]'), themeSwitch];
  const status = document.getElementById('themeStatus');
  const bridge = window.webkit?.messageHandlers?.kanlogAppearance;

  function applyTheme(name) {
    document.documentElement.dataset.theme = name;
    themeSwitch.dataset.appTheme = name === 'forest' ? 'linen' : 'forest';
    themeSwitch.setAttribute('aria-label', name === 'forest' ? '生成りに切り替える' : '深緑に切り替える');
    const palette = palettes[name];
    document.getElementById('themeBrandIcon').src = palette.icon;
    document.getElementById('themeFavicon').href = palette.icon;
    document.querySelector('meta[name="theme-color"]').content = palette.browserColor;
    for (const button of controls) {
      if (button !== themeSwitch) button.setAttribute('aria-pressed', String(button.dataset.appTheme === name));
    }
  }

  let selected = 'forest';
  try {
    if (localStorage.getItem(storageKey) === 'linen') selected = 'linen';
  } catch {}
  applyTheme(selected);

  async function chooseTheme(name) {
    if (name === selected) return;
    for (const button of controls) button.disabled = true;
    status.hidden = true;
    try {
      const actual = bridge ? await bridge.postMessage(name) : name;
      if (actual !== 'forest' && actual !== 'linen') throw new Error();
      selected = actual;
      applyTheme(selected);
      try {
        localStorage.setItem(storageKey, selected);
      } catch {
        if (!bridge) {
          status.textContent = 'このブラウザでは外観の設定を保存できません。';
          status.hidden = false;
        }
      }
    } catch {
      status.textContent = '外観を切り替えられませんでした。もう一度お試しください。';
      status.hidden = false;
    } finally {
      for (const button of controls) button.disabled = false;
    }
  }

  for (const button of controls) {
    button.addEventListener('click', () => chooseTheme(button.dataset.appTheme));
  }
  if (bridge) {
    for (const button of controls) button.disabled = true;
    bridge.postMessage('current').then(name => {
      if (name === 'forest' || name === 'linen') {
        selected = name;
        applyTheme(name);
      }
    }).catch(() => {}).finally(() => {
      for (const button of controls) button.disabled = false;
    });
  }
})();
