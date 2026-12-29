import React, { useEffect, useState } from 'react';
import {
  ArrowDownToLine,
  Check,
  Copy,
  ExternalLink,
  Laptop,
  Monitor,
  Smartphone,
  Terminal,
} from 'lucide-react';
import { ACCENT_DESCRIPTIONS, getAccentName } from '../i18n/translations';

const OS_TABS = [
  { id: 'windows', label: 'Windows', client: 'Weasel / 小狼毫', Icon: Monitor },
  { id: 'macos', label: 'macOS', client: 'Squirrel / 鼠鬚管', Icon: Laptop },
  { id: 'linux', label: 'Linux', client: 'Fcitx5-Rime / IBus', Icon: Terminal },
  { id: 'android', label: 'Android', client: 'Fcitx5 / Trime', Icon: Smartphone },
  { id: 'ios', label: 'iOS', client: '元書 / Hamster', Icon: Smartphone },
];

function getInstallSteps(osId, locale) {
  const steps = {
    windows: {
      'zh-Hant': [
        { text: '下載並安裝 Rime Windows 客戶端：', link: { label: '小狼毫（Weasel）', href: 'https://rime.im/download/' } },
        { text: '右鍵點擊系統托盤的小狼毫圖標 →「用戶資料夾」，打開目錄：', copyPath: '%APPDATA%\\Rime' },
        { text: '將下載的 ZIP 壓縮包內所有 *.yaml 檔案直接解壓至該資料夾。' },
        { text: '再次右鍵小狼毫圖標 → 點選「重新部署（Redeploy）」。' },
        { text: '切換到小狼毫後，按 Ctrl + ` 或 F4 即可選用您的潮拼方案。' },
      ],
      'zh-Hans': [
        { text: '下载并安装 Rime Windows 客户端：', link: { label: '小狼毫（Weasel）', href: 'https://rime.im/download/' } },
        { text: '右键点击系统托盘的小狼毫图标 →「用户文件夹」，打开目录：', copyPath: '%APPDATA%\\Rime' },
        { text: '将下载的 ZIP 压缩包内所有 *.yaml 文件直接解压至该文件夹。' },
        { text: '再次右键小狼毫图标 → 点击「重新部署（Redeploy）」。' },
        { text: '切换到小狼毫后，按 Ctrl + ` 或 F4 即可选用您的潮拼方案。' },
      ],
      en: [
        { text: 'Download and install the Windows Rime client: ', link: { label: 'Weasel (小狼毫)', href: 'https://rime.im/download/' } },
        { text: 'Right-click the Weasel tray icon → User Folder (usually): ', copyPath: '%APPDATA%\\Rime' },
        { text: 'Extract all *.yaml files from your downloaded ZIP bundle into that folder.' },
        { text: 'Right-click the Weasel tray icon → Redeploy.' },
        { text: 'Press Ctrl + ` or F4 while typing to select your Teochew schema.' },
      ],
    },
    macos: {
      'zh-Hant': [
        { text: '下載並安裝 Rime macOS 客戶端：', link: { label: '鼠鬚管（Squirrel）', href: 'https://rime.im/download/' } },
        { text: '打開 Rime 用戶資料夾（若使用 Fcitx5-macOS 則為 ~/.local/share/fcitx5/rime）：', copyPath: '~/Library/Rime' },
        { text: '將下載的 ZIP 內所有 *.yaml 檔案解壓放進該目錄。' },
        { text: '點擊頂部選單欄輸入法圖標 →「部署（Deploy）」，或執行重載指令：', copyPath: '/Library/Input\\ Methods/Squirrel.app/Contents/MacOS/Squirrel --reload' },
        { text: '按 Ctrl + ` 或 F4 切換潮州話口音與拼寫前端。' },
      ],
      'zh-Hans': [
        { text: '下载并安装 Rime macOS 客户端：', link: { label: '鼠须管（Squirrel）', href: 'https://rime.im/download/' } },
        { text: '打开 Rime 用户文件夹（若使用 Fcitx5-macOS 则为 ~/.local/share/fcitx5/rime）：', copyPath: '~/Library/Rime' },
        { text: '将下载的 ZIP 内所有 *.yaml 文件解压放进该目录。' },
        { text: '点击顶部菜单栏输入法图标 →「部署（Deploy）」，或执行重载指令：', copyPath: '/Library/Input\\ Methods/Squirrel.app/Contents/MacOS/Squirrel --reload' },
        { text: '按 Ctrl + ` 或 F4 切换潮州话口音与拼写前端。' },
      ],
      en: [
        { text: 'Install Rime for macOS: ', link: { label: 'Squirrel (鼠鬚管)', href: 'https://rime.im/download/' } },
        { text: 'Open your Rime user folder (for Fcitx5-macOS use ~/.local/share/fcitx5/rime): ', copyPath: '~/Library/Rime' },
        { text: 'Extract all *.yaml files from the downloaded ZIP into that directory.' },
        { text: 'Click the menu bar input icon → Deploy, or reload from Terminal: ', copyPath: '/Library/Input\\ Methods/Squirrel.app/Contents/MacOS/Squirrel --reload' },
        { text: 'Press Ctrl + ` or F4 to choose your accent, frontend, or *_tone mode.' },
      ],
    },
    linux: {
      'zh-Hant': [
        { text: '透過發行版套件管理器安裝 fcitx5-rime（推薦）或 ibus-rime。' },
        { text: '將 ZIP 內所有 *.yaml 解壓至 Fcitx5-Rime 目錄：', copyPath: '~/.local/share/fcitx5/rime' },
        { text: '若使用 IBus-Rime，則解壓至：', copyPath: '~/.config/ibus/rime' },
        { text: '從 Fcitx5 / IBus 托盤選單點選「重新部署（Deploy）」。' },
        { text: '切換至 Rime 輸入法後按 F4 或 Ctrl + ` 選用潮拼方案。' },
      ],
      'zh-Hans': [
        { text: '通过发行版包管理器安装 fcitx5-rime（推荐）或 ibus-rime。' },
        { text: '将 ZIP 内所有 *.yaml 解压至 Fcitx5-Rime 目录：', copyPath: '~/.local/share/fcitx5/rime' },
        { text: '若使用 IBus-Rime，则解压至：', copyPath: '~/.config/ibus/rime' },
        { text: '从 Fcitx5 / IBus 托盘菜单点击「重新部署（Deploy）」。' },
        { text: '切换至 Rime 输入法后按 F4 或 Ctrl + ` 选用潮拼方案。' },
      ],
      en: [
        { text: 'Install fcitx5-rime (recommended) or ibus-rime via your distribution package manager.' },
        { text: 'Extract all *.yaml files into your Fcitx5-Rime folder: ', copyPath: '~/.local/share/fcitx5/rime' },
        { text: 'Or, if using IBus-Rime, extract them into: ', copyPath: '~/.config/ibus/rime' },
        { text: 'Trigger Deploy from the Fcitx5 or IBus tray menu.' },
        { text: 'Press F4 or Ctrl + ` to select your Teochew Peng’im schema.' },
      ],
    },
    android: {
      'zh-Hant': [
        { text: '安裝推薦客戶端（支援同鍵盤切換英／普／潮）：', link: { label: 'Fcitx5 for Android + Rime 插件', href: 'https://github.com/fcitx5-android/fcitx5-android' } },
        { text: '在 Fcitx5 設定的「輸入法」中啟用 Rime。' },
        { text: '打開手機「檔案」App → 側邊欄選「Fcitx 5 for Android」→ 進入目錄：', copyPath: 'data/rime/' },
        { text: '將 ZIP 內所有 *.yaml 複製進該目錄（同文輸入法 Trime 請放至 /sdcard/rime），回到 Rime 選單點選「部署」。' },
      ],
      'zh-Hans': [
        { text: '安装推荐客户端（支持同键盘切换英／普／潮）：', link: { label: 'Fcitx5 for Android + Rime 插件', href: 'https://github.com/fcitx5-android/fcitx5-android' } },
        { text: '在 Fcitx5 设置的「输入法」中启用 Rime。' },
        { text: '打开手机「文件」App → 侧边栏选「Fcitx 5 for Android」→ 进入目录：', copyPath: 'data/rime/' },
        { text: '将 ZIP 内所有 *.yaml 复制进该目录（同文输入法 Trime 请放至 /sdcard/rime），回到 Rime 菜单点击「部署」。' },
      ],
      en: [
        { text: 'Install the recommended Android client: ', link: { label: 'Fcitx5 for Android + Rime Plugin', href: 'https://github.com/fcitx5-android/fcitx5-android' } },
        { text: 'Enable Rime inside Fcitx5 → Input Methods settings.' },
        { text: 'Open your Files app (DocumentsUI) → Fcitx 5 for Android → navigate to: ', copyPath: 'data/rime/' },
        { text: 'Copy all *.yaml files from the ZIP inside (or /sdcard/rime for Trime), then tap Deploy in Rime settings.' },
      ],
    },
    ios: {
      'zh-Hant': [
        { text: '於 App Store 安裝「元書輸入法」或「倉輸入法（Hamster）」，並在「設定 → 一般 → 鍵盤」中啟用。' },
        { text: '在 Safari 直接點擊左側下載對應口音的 pengim-ime-*.zip（會儲存於「檔案」App）。' },
        { text: '打開元書或倉輸入法 → 選擇「壓縮包導入新方案」→ 選取剛下載的 ZIP 檔案。' },
        { text: '點擊「重新部署」，即可在方案列表中切換使用潮拼輸入法！' },
      ],
      'zh-Hans': [
        { text: '于 App Store 安装「元书输入法」或「仓输入法（Hamster）」，并在「设置 → 通用 → 键盘」中启用。' },
        { text: '在 Safari 直接点击左侧下载对应口音的 pengim-ime-*.zip（会保存于「文件」App）。' },
        { text: '打开元书或仓输入法 → 选择「压缩包导入新方案」→ 选取刚下载的 ZIP 文件。' },
        { text: '点击「重新部署」，即可在方案列表中切换使用潮拼输入法！' },
      ],
      en: [
        { text: 'Install 元书输入法 or Hamster (仓输入法) from the App Store and enable it in Settings → General → Keyboard.' },
        { text: 'Download your chosen pengim-ime-*.zip bundle in Safari (saved to the Files app).' },
        { text: 'Open the app → Import Schema from ZIP (压缩包导入新方案) → pick the downloaded ZIP.' },
        { text: 'Tap Redeploy and select your Teochew Peng’im schema.' },
      ],
    },
  };
  return steps[osId]?.[locale] || steps.windows.en;
}

export default function DownloadInstall({ locale, t, meta, selectedBundle, setSelectedBundle }) {
  const [osTab, setOsTab] = useState('macos');
  const [releaseVersion, setReleaseVersion] = useState(meta?.version || 'v0.1.0');
  const [copiedPath, setCopiedPath] = useState('');

  // Auto-detect visitor OS for immediate relevance
  useEffect(() => {
    const ua = navigator.userAgent.toLowerCase();
    if (/iphone|ipad|ipod/.test(ua)) setOsTab('ios');
    else if (/android/.test(ua)) setOsTab('android');
    else if (/win/.test(ua)) setOsTab('windows');
    else if (/mac/.test(ua)) setOsTab('macos');
    else if (/linux/.test(ua)) setOsTab('linux');
  }, []);

  // Dynamically refresh latest release tag from GitHub Releases API (with safe build-time fallback)
  useEffect(() => {
    let cancelled = false;
    fetch('https://api.github.com/repos/CharKwayTeow/pengim-ime/releases/latest', {
      headers: { Accept: 'application/vnd.github+json' },
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!cancelled && data?.tag_name) {
          setReleaseVersion(data.tag_name);
        }
      })
      .catch(() => {
        // Silently keep build-time meta.version fallback
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const accents = meta?.accents || [];
  const bundleFilename = `pengim-ime-${releaseVersion}-${selectedBundle}.zip`;
  const downloadUrl = `https://github.com/CharKwayTeow/pengim-ime/releases/download/${releaseVersion}/${bundleFilename}`;

  const handleCopyPath = async (pathText) => {
    try {
      await navigator.clipboard.writeText(pathText);
      setCopiedPath(pathText);
      setTimeout(() => setCopiedPath(''), 1800);
    } catch {
      // Ignore if clipboard unavailable
    }
  };

  return (
    <section id="download" className="section">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">{t.download.kicker}</span>
            <h2 className="section-title">{t.download.title}</h2>
            <p className="section-desc">{t.download.desc}</p>
          </div>
          <span className="schema-tag">
            {t.download.latestRelease}: {releaseVersion}
          </span>
        </div>

        <div className="download-grid">
          {/* Step 1: Accent Bundle Picker */}
          <div className="sheet sheet-section">
            <h3 style={{ fontSize: '1.22rem', marginBottom: 14 }}>{t.download.step1Title}</h3>

            <div className="bundle-list" role="radiogroup" aria-label={t.download.step1Title}>
              {accents.map((acc) => {
                const active = selectedBundle === acc.id;
                return (
                  <button
                    key={acc.id}
                    type="button"
                    id={`bundle-opt-${acc.id}`}
                    role="radio"
                    aria-checked={active}
                    className={`bundle-option ${active ? 'is-active' : ''}`}
                    onClick={() => setSelectedBundle(acc.id)}
                  >
                    <div>
                      <div className="bundle-title">
                        <span>{getAccentName(acc.id, locale)}</span>
                        <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
                          {acc.id}
                        </span>
                      </div>
                      <div className="bundle-sub">{ACCENT_DESCRIPTIONS[acc.id]?.[locale]}</div>
                    </div>
                  </button>
                );
              })}

              <button
                type="button"
                id="bundle-opt-all"
                role="radio"
                aria-checked={selectedBundle === 'all'}
                className={`bundle-option ${selectedBundle === 'all' ? 'is-active' : ''}`}
                onClick={() => setSelectedBundle('all')}
              >
                <div>
                  <div className="bundle-title">
                    <span>{t.download.allBundleTitle}</span>
                    <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
                      all
                    </span>
                  </div>
                  <div className="bundle-sub">{t.download.allBundleDesc}</div>
                </div>
              </button>
            </div>

            <div className="bundle-cta-card">
              <div>
                <div className="bundle-filename">{bundleFilename}</div>
                <p style={{ fontSize: '0.8rem', color: 'var(--ink-muted)', marginTop: 4 }}>
                  {selectedBundle === 'all'
                    ? t.download.allBundleDesc
                    : t.download.singleBundleDesc}
                </p>
              </div>
              <a
                id="download-zip-btn"
                href={downloadUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn--primary"
                style={{ width: '100%' }}
              >
                <ArrowDownToLine size={17} />
                {t.download.downloadBtn}
              </a>
              <a
                href="https://github.com/CharKwayTeow/pengim-ime/releases"
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  fontSize: '0.82rem',
                }}
              >
                {t.download.allReleasesLink}
                <ExternalLink size={13} />
              </a>
            </div>
          </div>

          {/* Step 2: OS Installation Guide */}
          <div className="sheet sheet-section">
            <h3 style={{ fontSize: '1.22rem', marginBottom: 14 }}>{t.download.step2Title}</h3>

            <div className="os-tabs" role="tablist" aria-label="Operating system">
              {OS_TABS.map(({ id, label, Icon }) => (
                <button
                  key={id}
                  type="button"
                  id={`os-tab-${id}`}
                  role="tab"
                  aria-selected={osTab === id}
                  aria-controls={`os-panel-${id}`}
                  className={`os-tab ${osTab === id ? 'is-active' : ''}`}
                  onClick={() => setOsTab(id)}
                >
                  <Icon size={15} />
                  {label}
                </button>
              ))}
            </div>

            {OS_TABS.map(({ id, label, client }) => {
              const tabSteps = getInstallSteps(id, locale);
              const isActive = osTab === id;
              return (
                <div
                  key={id}
                  id={`os-panel-${id}`}
                  role="tabpanel"
                  aria-labelledby={`os-tab-${id}`}
                  hidden={!isActive}
                >
                  <h4 className="sr-only">
                    {label} ({client})
                  </h4>
                  <ol className="install-steps">
                    {tabSteps.map((step, i) => (
                      <li key={i} className="install-step">
                        <span className="step-num">{i + 1}</span>
                        <div>
                          <span>{step.text}</span>
                          {step.link && (
                            <a
                              href={step.link.href}
                              target="_blank"
                              rel="noopener noreferrer"
                              style={{ fontWeight: 600 }}
                            >
                              {step.link.label}
                            </a>
                          )}
                          {step.copyPath && (
                            <button
                              type="button"
                              className="path-copy"
                              onClick={() => handleCopyPath(step.copyPath)}
                              title="Copy path"
                            >
                              <span>{step.copyPath}</span>
                              {copiedPath === step.copyPath ? (
                                <Check size={13} style={{ color: 'var(--celadon)' }} />
                              ) : (
                                <Copy size={13} />
                              )}
                            </button>
                          )}
                        </div>
                      </li>
                    ))}
                  </ol>
                </div>
              );
            })}

            <div className="callout">
              <strong>{t.download.existingRimeWarnTitle}</strong> {t.download.existingRimeWarnBody}
            </div>
          </div>
        </div>

        {/* Daily Typing Tips */}
        <div className="tips-grid">
          <div className="tip-card">
            <h4>{t.download.tip1Title}</h4>
            <p>{t.download.tip1Body}</p>
          </div>
          <div className="tip-card">
            <h4>{t.download.tip2Title}</h4>
            <p>{t.download.tip2Body}</p>
          </div>
          <div className="tip-card">
            <h4>{t.download.tip3Title}</h4>
            <p>{t.download.tip3Body}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
