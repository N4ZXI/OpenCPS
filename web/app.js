/* OpenCPS browser UI — no build step, talks only to the local OpenCPS server. */
(() => {
  'use strict';

  // -------------------------------------------------------------------------
  // Basics
  // -------------------------------------------------------------------------
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const attr = (v) => esc(v).replace(/\n/g, ' ');
  const fmt = (n) => Number(n || 0).toLocaleString('en-US');

  const ICONS = {
    radio: '<rect x="4" y="2.5" width="16" height="19" rx="3"/><rect x="8" y="6" width="8" height="4.5" rx="1"/><circle cx="9" cy="15" r="1" fill="currentColor" stroke="none"/><circle cx="12" cy="15" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="15" r="1" fill="currentColor" stroke="none"/><path d="M9 18.5h6"/>',
    list: '<path d="M8 6h12M8 12h12M8 18h12"/><circle cx="3.5" cy="6" r="1" fill="currentColor" stroke="none"/><circle cx="3.5" cy="12" r="1" fill="currentColor" stroke="none"/><circle cx="3.5" cy="18" r="1" fill="currentColor" stroke="none"/>',
    layers: '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 12 9 5 9-5"/><path d="m3 16 9 5 9-5"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    pin: '<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    sliders: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3"/><path d="M1 14h6M9 8h6M17 16h6"/>',
    save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><path d="M17 21v-8H7v8M7 3v5h8"/>',
    folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v5M14 11v5"/>',
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    clipboard: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
    up: '<path d="m18 15-6-6-6 6"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5M3 21v-5h5"/>',
    help: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    check: '<path d="m20 6-11 11-5-5"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/>',
    antenna: '<path d="M12 13v8M8 21h8M5 5a10 10 0 0 0 0 8M19 5a10 10 0 0 1 0 8M8 7.5a6 6 0 0 0 0 4M16 7.5a6 6 0 0 1 0 4"/><circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
    cable: '<path d="M4 4v6a4 4 0 0 0 4 4h1M20 20v-6a4 4 0 0 0-4-4h-1M6 2v4M10 2v4M14 20v4M18 20v4M8 12h8"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    arrowright: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  };
  const icon = (name, cls = '') => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ICONS.info}</svg>`;
  const helpDot = (key) => `<button type="button" class="help-dot" data-action="open-help" data-help="${esc(key)}" title="Explain this" aria-label="Explain this field">?</button>`;

  const HELP = {
    name: { title: 'Channel name', html: `<p>The name the radio shows for this channel. It can hold up to <b>10 plain ASCII characters</b> (letters, numbers, spaces and common symbols).</p><p>Short names are easier to read on the radio's small display. Example: <code>WX1</code> or <code>2M CALL</code>.</p>` },
    type: { title: 'Channel type', html: `<p><b>Analog (FM)</b> sends and receives ordinary FM voice. Tones (CTCSS/DCS) decide which radios open the squelch.</p><p><b>Digital (DMR)</b> sends and receives DMR Tier II. It uses a color code, time slots and a contact (talkgroup or radio).</p><p><b>Mixed</b> receives both analog and digital. The two "Mixed" choices decide which mode the radio uses when you press PTT: <b>transmit analog</b> or <b>transmit digital</b>. A mixed channel still needs digital fields (color code, slot, contact) for its DMR side.</p>` },
    frequencies: { title: 'Receive and transmit frequencies', html: `<p><b>RX frequency</b> is where the radio listens. <b>TX frequency</b> is where it transmits, in MHz, with up to 5 decimal places. The radio covers <b>136–480 MHz</b> on this firmware.</p><ul><li><b>Simplex</b> (direct radio to radio): set TX equal to RX.</li><li><b>Repeater</b>: RX is the repeater's output; TX is its input (usually RX plus or minus 600 kHz on 2 m, or 5 MHz on 70 cm).</li></ul><div class="example">Example: a 2 m repeater outputs on <code>147.270</code> and listens on <code>147.870</code>. RX = 147.8700? No — RX = 147.2700, TX = 147.8700 (+600 kHz).</div><p>Use the <b>TX = RX</b> button for a simplex channel.</p>` },
    tone: { title: 'RX and TX tones (CTCSS / DCS)', html: `<p>Tones are quiet signals sent with your voice. They let you talk through a repeater, or keep your speaker quiet until the right tone arrives.</p><ul><li><b>TX tone</b>: what your radio adds when it transmits. For a repeater, this must match the repeater's input tone.</li><li><b>RX tone</b>: what your radio waits for before it opens the speaker. Set it to the repeater's output tone, or leave it off to hear everyone.</li></ul><p><b>CTCSS</b> is a low continuous tone in Hz (for example 100.0 Hz). <b>DCS</b> is a digital code (for example 023). <b>DCS inverted</b> uses the inverted form of the code; try plain DCS first.</p>` },
    cc: { title: 'Color code (CC)', html: `<p>A <b>color code</b> is like a CTCSS tone for DMR. It is a number from <b>0 to 15</b> that separates two DMR systems sharing the same frequency.</p><p>Your radio only opens for digital signals with the right RX color code, and it marks its own transmissions with the TX color code. For a repeater or hotspot, set both to the repeater's color code (often shown as <code>CC1</code>, <code>CC2</code>, and so on).</p><p>Most DMR repeaters use CC 1. If digital reception is silent but the signal is strong, a wrong color code is a common cause.</p>` },
    slot: { title: 'Time slot (TS1 / TS2)', html: `<p>DMR divides each frequency into two alternating <b>time slots</b>, TS1 and TS2. A repeater can carry two separate conversations at once, one on each slot.</p><p><b>RX time slot</b> is the slot your radio listens to. <b>TX time slot</b> is the slot it transmits on. For a repeater channel, set both to the slot the talkgroup uses (often TS1 for local talkgroups and TS2 for others, but this varies by repeater).</p><p>For direct radio-to-radio DMR (simplex), turn off <b>Use time slots</b> instead.</p>` },
    use_slots: { title: 'Use time slots (DMR simplex)', html: `<p>When this is <b>on</b>, the channel behaves like a normal repeater channel: RX and TX time slots are used separately.</p><p>When it is <b>off</b>, the radio uses DMR <b>simplex</b> mode: both radios transmit and receive on the same frequency without a repeater, and the time slot setting is not used. Use this for hotspot channels or direct DMR contacts.</p>` },
    policy: { title: 'Transmit when', html: `<p>This tells the radio when it may start a digital transmission:</p><ul><li><b>Always</b>: transmit immediately when you press PTT. This is the normal setting for most channels.</li><li><b>When color code is free</b>: wait if another DMR signal with the same color code is already on the channel.</li><li><b>When channel is free</b>: wait if any signal is already on the channel.</li></ul><p>The second and third options reduce collisions on busy shared channels.</p>` },
    contact: { title: 'Contact (talkgroup or radio)', html: `<p>The <b>contact</b> is who you call when you press PTT on a digital channel. It can be:</p><ul><li>A <b>group</b> contact (talkgroup), such as TG 9 Local or TG 91 Worldwide.</li><li>A <b>private</b> contact (one radio's DMR ID).</li><li>An <b>all call</b>.</li></ul><p>The contact's DMR ID is sent with your call. Create and edit contacts under <b>DMR → Contacts</b>.</p><p>For a hotspot channel, set the contact to the talkgroup you want to use, usually a group contact on TS2 (check your hotspot's settings).</p>` },
    rx_group: { title: 'RX group list', html: `<p>An <b>RX group list</b> is a set of contacts that a digital channel listens for. When a call arrives on the channel, the radio checks whether its talkgroup is in this list; if it is, you hear it.</p><p>For a hotspot, add your talkgroups to a group and select it here. For a repeater channel, choose the list with the talkgroups you expect on that slot. If you leave this as <b>None</b>, the radio only hears calls to the channel's own contact.</p>` },
    scan_list: { title: 'Scan list', html: `<p>A <b>scan list</b> is a group of channels the radio steps through when scan is on. Choose the list that should include this channel.</p><p>Edit scan lists under <b>DMR → Scan lists</b>. A scan list can hold up to 50 channels, and each channel can be in only one scan list at a time (the scan lists themselves can contain many channels).</p>` },
    power: { title: 'Transmit power', html: `<p><b>High</b> gives the radio's full output (up to 7 W on the GD-88). <b>Low</b> saves battery, makes your signal smaller and is required for some services.</p><p>Many channels have legal limits lower than the radio's maximum. For example, MURS is limited to 2 W and the low-power GMRS channels (8–14) to 0.5 W. The radio cannot enforce those limits; choose the lowest power that works.</p>` },
    bandwidth: { title: 'Bandwidth', html: `<p><b>Narrow</b> uses 12.5 kHz channel spacing; <b>Wide</b> uses 25 kHz.</p><p>Use narrow for most modern repeaters, DMR, MURS, GMRS and weather. Use wide for legacy 25 kHz FM simplex and older repeaters. If a repeater sounds quiet or distorted, try the other setting.</p>` },
    rx_only: { title: 'Receive only', html: `<p>When this is on, the radio cannot transmit on the channel. Use it for weather broadcasts, monitoring, and any frequency where transmitting is not allowed.</p>` },
    shortcut_blocks: { title: 'Shortcut channel blocks', html: `<p>Shortcut blocks add a ready-made set of channels in one step. Each block goes into its own zone, or into the zone you choose. Existing channels are never changed.</p><ul><li><b>MURS</b>: the five US VHF MURS channels.</li><li><b>GMRS</b>: channels 1–22, the eight repeater input frequencies (23–30) set as simplex, and the eight repeater channels.</li><li><b>NOAA Weather</b>: the seven weather channels, receive only.</li><li><b>2 m Calling</b> and <b>70 cm Calling</b>: the national calling frequencies plus common simplex spots.</li><li><b>Dot-Frequencies</b>: the 15 VHF and UHF business "dot" channels (Red Dot, Purple, Blue, Green, White, Black, Orange, Brown, Yellow, J, K, S-Silver, S-Gold, S-Red, S-Blue).</li></ul><p>After adding a block, check the frequency rules for your country and add local repeater tones under Channels.</p>` },
    zones: { title: 'Zones (banks)', html: `<p>A <b>zone</b> is a bank of channels. On the radio you pick a zone first, then turn the channel knob through the channels in that zone. The same channel belongs to one zone; if you want it in two places, paste a copy.</p><p>Zones and channels are stored in order. When the codeplug is written, channels are packed together with no gaps, and removed channels leave no blank entries. The radio's published limit is about 16 zones of 250 channels each; later firmware can hold more (up to 4,000 channels), but those larger layouts are not guaranteed.</p>` },
    blank_channels: { title: 'Removed channels and blank positions', html: `<p>This radio does not store channels in numbered slots with gaps. Channels are kept as one packed list inside their zones, in the order shown in the grid.</p><p>When you delete a channel or move channels, the ones after them move up. When you write to the radio, only existing channels are sent; old channel data beyond the end of the new list is cleared. So channel numbers do not stay tied to a memory position, and a removed channel cannot be reached on the radio.</p>` },
    dmr_overview: { title: 'How DMR pieces fit together', html: `<p>DMR programming is easier if you think in four layers:</p><ul><li><b>Contacts</b>: who you can call. A talkgroup (group), one radio (private), or everyone (all call), each with a DMR ID.</li><li><b>RX group lists</b>: which contacts a channel listens for.</li><li><b>Channels</b>: frequency, color code, time slot, transmit contact and RX group.</li><li><b>Zones</b>: the banks those channels live in.</li></ul><p>Your own <b>DMR ID</b> identifies your radio to the network. Set it in Overview → Radio identity.</p><div class="example"><b>Typical hotspot channel:</b> frequency 434.000 MHz, digital, CC 1, RX/TX TS 2, use time slots on, contact <code>TG 9 Local</code>, RX group with your talkgroups, scan list optional.</div>` },
    contacts: { title: 'Contacts', html: `<p>Contacts are the talkgroups and individual radios you call on DMR. Each has a <b>name</b> (up to 10 characters, shown on the radio), a <b>DMR ID</b> (1–16,777,215), and a <b>type</b>.</p><ul><li><b>Group</b>: a talkgroup such as 9 (Local), 91 (Worldwide) or 3100 (USA).</li><li><b>Private</b>: one person's radio ID.</li><li><b>All call</b>: broadcasts to every radio on the system.</li></ul><p>If you delete or reorder contacts, channels and RX groups that used them are updated automatically.</p>` },
    rx_groups: { title: 'RX group lists', html: `<p>An RX group list holds up to 100 contacts. A digital channel that uses the list can receive calls from any talkgroup in it.</p><p>Typical use: one group for the talkgroups you monitor on TS1 and another for TS2. Assign a group to a channel in the channel editor.</p>` },
    scan_lists: { title: 'Scan lists', html: `<p>A scan list holds up to 50 channels for the radio's scan function. You can also choose what happens when you press PTT while scan has stopped on a channel: transmit on the current channel, the last used channel, or a fixed channel.</p><p><b>Talk back</b> lets PTT reply on the channel where scan stopped. When you move or delete channels, scan lists follow them automatically.</p>` },
    repeaters: { title: 'Repeaters nearby', html: `<p>Type an address, city, postcode or <code>latitude,longitude</code>. The tool finds the place with OpenStreetMap, then searches the free <a href="https://hearham.com/repeaters" target="_blank" rel="noopener">HearHam</a> repeater directory, sorted by distance.</p><p>Select FM or DMR repeaters and press <b>Add selected</b>. For FM, the repeater's output becomes RX, its input becomes TX, and the listed CTCSS tone is set. For DMR, RX/TX and color code are set, both time slots start on TS1, and the contact is <code>TG 9 Local</code>. A repeater that supports both FM and DMR adds two channels.</p><p>Listings can be out of date. Check the repeater's own page or the local frequency coordinator before transmitting. Repeaters running D-STAR, YSF, P25 or NXDN cannot be used by this radio and are shown as not supported.</p>` },
    write_safety: { title: 'Writing safely to the radio', html: `<p>Before writing, the tool saves a copy of the image it is about to send in <code>backups/</code>. A copy of what was read from the radio is saved there too.</p><p>Use <b>Save copy → Radio image (.bin)</b> to keep a known-good backup. Writing replaces the whole memory: channels, zones, contacts, RX groups, scan lists and settings.</p><p>Keep the cable connected and the radio switched on until the transfer ends. After writing, the radio restarts and may ignore requests for about 30 seconds.</p><p>If a transfer is interrupted, wait a few seconds and read again. The tool verifies every transfer with the radio's checksum.</p>` },
    csv: { title: 'CSV import and export', html: `<p><b>Channels CSV</b> has one row per channel, with zone, position, name, frequencies, type, tones, color codes, slots, contact, RX group and scan list. Import supports two modes:</p><ul><li><b>Append</b>: add channels to zones with the same name, or create new zones.</li><li><b>Replace</b>: remove every existing zone and channel, then load the CSV.</li></ul><p><b>Contacts CSV</b> uses <code>id,name,dmr_id,type</code>. It also accepts RadioID.net style headings (<code>RADIO_ID</code>, <code>CALLSIGN</code>).</p><p>Export first to get a template with the exact column names.</p>` },
    dmr_id: { title: 'Your DMR ID', html: `<p>Your <b>DMR ID</b> is the number assigned to you (usually by RadioID.net). It is sent with every DMR transmission so other radios and networks can identify you.</p><p>Enter your own ID, not a talkgroup number. If you do not have one yet, leave it as 0 for local simplex use and apply for an ID before using DMR networks.</p>` },
    updates: { title: 'Software updates', html: `<p><b>Check for updates</b> asks GitHub for the newest public release of OpenCPS. Your copy compares its version number with the release tag.</p><p><b>Download and install</b> downloads the release archive, checks that it is a complete OpenCPS release with the expected version, and replaces the program files. Radio backups, saved codeplugs and cached data are kept. A copy of the replaced program files is saved in <code>data/update-backups/</code>.</p><p>OpenCPS restarts by itself after installing. Save your codeplug first: the restart reloads the latest saved backup, so unsaved changes are not kept. You need internet access to GitHub to check or download.</p>` },
  };

  // -------------------------------------------------------------------------
  // State & API
  // -------------------------------------------------------------------------
  const S = {
    data: null, cp: null, meta: null, radio: null,
    view: 'overview',
    zoneUid: null, selectedChannels: new Set(), clipboard: [],
    contactTab: 'contacts', contactQuery: '', selectedContacts: new Set(),
    settingsTab: 'radio', settingsDraft: {}, settingById: {},
    repQuery: { address: localStorage.getItem('opencps.address') || '', radius: Number(localStorage.getItem('opencps.radius') || 50), unit: localStorage.getItem('opencps.unit') || 'mi', modes: localStorage.getItem('opencps.modes') || 'addable' },
    repResult: null, repSelected: new Set(), repTarget: '',
    modalJobRunning: false, modalJobKind: null, jobTimer: null, modalStack: [],
    update: null, updateTarget: '', updateTimer: null, updateWaitTimer: null,
  };
  const VIEWS = { overview: 'Overview', channels: 'Channels', zones: 'Zones', dmr: 'DMR', repeaters: 'Repeaters nearby', settings: 'Settings' };
  const VALID_VIEWS = Object.keys(VIEWS);
  const currentView = () => { const h = location.hash.replace(/^#/, '').split('?')[0]; return VALID_VIEWS.includes(h) ? h : 'overview'; };

  async function apiGet(path) {
    let res;
    try { res = await fetch(path, { cache: 'no-store' }); } catch (e) { throw new Error('Cannot reach the local OpenCPS server. Is app.py still running?'); }
    let json;
    try { json = await res.json(); } catch (e) { throw new Error('The local server sent an invalid answer.'); }
    if (!res.ok || !json.ok) throw new Error(json.error || `Request failed (${res.status}).`);
    return json.data;
  }
  async function api(path, body) {
    let res;
    try { res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) }); } catch (e) { throw new Error('Cannot reach the local OpenCPS server. Is app.py still running?'); }
    let json;
    try { json = await res.json(); } catch (e) { throw new Error('The local server sent an invalid answer.'); }
    if (!res.ok || !json.ok) throw new Error(json.error || `Request failed (${res.status}).`);
    return json.data;
  }
  async function tryPost(path, body) { try { return await api(path, body); } catch (e) { toast(e.message, 'error'); return null; } }

  function toast(message, type = 'ok', ms) {
    const root = $('#toast-root');
    const el = document.createElement('div');
    el.className = `toast ${type === 'ok' ? '' : type}`;
    el.innerHTML = `${icon(type === 'ok' ? 'check' : type === 'warn' ? 'alert' : 'alert')}<span>${esc(message)}</span><button type="button" aria-label="Dismiss">×</button>`;
    el.querySelector('button').addEventListener('click', () => el.remove());
    root.appendChild(el);
    setTimeout(() => el.remove(), ms || (type === 'error' ? 11000 : 6000));
  }

  function pruneState() {
    const zones = S.cp.zones || [];
    if (!zones.some((z) => z.uid === S.zoneUid)) S.zoneUid = zones[0]?.uid || null;
    const zone = zones.find((z) => z.uid === S.zoneUid);
    const valid = new Set((zone?.channels || []).map((c) => c.uid));
    S.selectedChannels = new Set([...S.selectedChannels].filter((u) => valid.has(u)));
    const contactUids = new Set((S.cp.contacts || []).map((c) => c.uid));
    S.selectedContacts = new Set([...S.selectedContacts].filter((u) => contactUids.has(u)));
    const allCh = allChannels();
    if (!S.repTarget || !zones.some((z) => z.uid === S.repTarget)) S.repTarget = '';
  }
  async function refresh(opts) {
    const state = await apiGet('/api/state');
    S.data = state; S.cp = state.codeplug; S.meta = state.meta; S.radio = state.radio;
    S.settingById = {};
    for (const g of S.meta.settings.tabs) for (const it of g.items) S.settingById[it.id] = it;
    // Drop pending setting edits only when the radio/file changed underneath them.
    pruneState();
    if (!opts || !opts.deferRender) render();
  }
  const allChannels = () => (S.cp?.zones || []).flatMap((z) => z.channels);
  const currentZone = () => S.cp.zones.find((z) => z.uid === S.zoneUid) || S.cp.zones[0];
  const contactByUid = (uid) => S.cp.contacts.find((c) => c.uid === uid);
  const channelType = (t) => ({ analog: 'FM', digital: 'DMR', both_tx_analog: 'MIX FM', both_tx_digital: 'MIX DMR' }[t] || t);
  const typeBadgeClass = (t) => t === 'analog' ? 'analog' : t === 'digital' ? 'dmr' : 'mixed';
  const toneText = (c, side = 'tx') => {
    const k = c[`${side}_tone_kind`];
    if (!k || k === 'off') return '';
    const val = c[`${side}_tone`] || '';
    return k === 'ctcss' ? `${val} Hz` : k === 'dcs' ? `DCS ${val}` : `DCS ${val} inv`;
  };
  const slotText = (c) => !c.use_slots ? 'Simplex' : `TS${c.rx_slot}/${c.tx_slot}`;
  const ccText = (c) => c.rx_color_code === c.tx_color_code ? `${c.rx_color_code}` : `${c.rx_color_code}/${c.tx_color_code}`;
  const zoneChannelCount = (zone) => zone.channels.length;
  const totalChannels = () => allChannels().length;

  // -------------------------------------------------------------------------
  // Modals
  // -------------------------------------------------------------------------
  function openModal(html) {
    $('#modal-root').innerHTML = html;
    document.body.style.overflow = 'hidden';
    const focusable = $('#modal-root input:not([type=hidden]):not([disabled]), #modal-root select:not([disabled]), #modal-root textarea:not([disabled])');
    if (focusable) setTimeout(() => { try { focusable.focus({ preventScroll: true }); } catch (e) {} }, 30);
  }
  function closeModal(force = false) {
    if (S.modalJobRunning && !force) { toast('A radio transfer is in progress. Keep the cable connected until it finishes.', 'warn'); return; }
    if (S.jobTimer) { clearTimeout(S.jobTimer); S.jobTimer = null; }
    S.modalJobRunning = false; S.modalJobKind = null;
    const root = $('#modal-root');
    if (S.modalStack.length) {
      // A help window was opened on top of a form; return to that form as it was.
      const prev = S.modalStack.pop();
      root.innerHTML = '';
      root.appendChild(prev);
      document.body.style.overflow = 'hidden';
      return;
    }
    root.innerHTML = '';
    document.body.style.overflow = '';
  }
  function openLayeredModal(html) {
    // Keep an open form alive underneath a help window.
    const current = $('#modal-root').querySelector(':scope > .modal-backdrop');
    if (current) { current.remove(); S.modalStack.push(current); }
    openModal(html);
    const focusBtn = $('#modal-root .modal-foot .btn.primary') || $('#modal-root .modal-close');
    if (focusBtn) setTimeout(() => { try { focusBtn.focus({ preventScroll: true }); } catch (e) {} }, 30);
  }
  const closeBtn = `<button type="button" class="modal-close" data-action="modal-close" aria-label="Close">×</button>`;
  function modalShell({ title, sub = '', ico = 'radio', body = '', foot = '', size = '', closable = true }) {
    return `<div class="modal-backdrop" data-action="modal-backdrop"><div class="modal ${size}" role="dialog" aria-modal="true" aria-label="${attr(title)}">
      <div class="modal-head"><div class="m-ico">${icon(ico)}</div><div><h2>${esc(title)}</h2>${sub ? `<div class="sub">${sub}</div>` : ''}</div>${closable ? closeBtn : ''}</div>
      ${body}${foot ? `<div class="modal-foot">${foot}</div>` : ''}</div></div>`;
  }
  const cancelBtn = `<button type="button" class="btn ghost" data-action="modal-close">Cancel</button>`;
  function openHelp(key) {
    const h = HELP[key];
    if (!h) return;
    openLayeredModal(modalShell({ title: h.title, ico: 'help', body: `<div class="modal-body"><div class="help-content">${h.html}</div></div>`, foot: `<button type="button" class="btn primary" data-action="modal-close">Got it</button>`, size: 'slim' }));
  }
  function openHelpText(title, text) {
    openLayeredModal(modalShell({ title, ico: 'help', body: `<div class="modal-body"><div class="help-content"><p>${esc(text)}</p></div></div>`, foot: `<button type="button" class="btn primary" data-action="modal-close">Got it</button>`, size: 'slim' }));
  }
  async function withButton(btn, fn) {
    if (btn.disabled) return;
    const old = btn.innerHTML; btn.disabled = true; btn.innerHTML = 'Working…';
    try { await fn(); } catch (e) { toast(e.message, 'error'); } finally { if (document.body.contains(btn)) { btn.disabled = false; btn.innerHTML = old; } }
  }
  function confirmModal({ title, html, confirmLabel = 'Delete', danger = true, onConfirm }) {
    openModal(modalShell({ title, ico: danger ? 'trash' : 'help', size: 'slim', body: `<div class="modal-body"><div class="help-content">${html}</div></div>`, foot: `${cancelBtn}<button type="button" class="btn ${danger ? 'danger' : 'primary'}" id="confirm-ok">${esc(confirmLabel)}</button>` }));
    $('#confirm-ok').addEventListener('click', (e) => withButton(e.currentTarget, async () => {
      const keep = await onConfirm();
      if (keep !== false) closeModal(true);
    }));
  }

  // -------------------------------------------------------------------------
  // Shell
  // -------------------------------------------------------------------------
  function render() {
    if (!S.cp) return;
    const view = currentView(); S.view = view;
    const html = { overview: viewOverview, channels: viewChannels, zones: viewZones, dmr: viewDmr, repeaters: viewRepeaters, settings: viewSettings }[view]();
    $('#app').innerHTML = `<div class="shell">${sidebar(view)}<div class="main">${topbar(view)}<main class="view view-enter" id="view">${html}</main></div></div>`;
    if (view === 'settings') updateSettingsUI();
  }
  function sidebar(view) {
    const nav = [
      ['overview', 'radio', 'Overview', ''],
      ['channels', 'list', 'Channels', fmt(totalChannels())],
      ['zones', 'layers', 'Zones', String(S.cp.zones.length)],
      ['dmr', 'users', 'DMR', String(S.cp.contacts.length)],
      ['repeaters', 'pin', 'Repeaters nearby', ''],
      ['settings', 'sliders', 'Settings', ''],
    ];
    const dirty = S.cp.dirty;
    return `<aside class="sidebar">
      <div class="brand"><div class="brand-mark">OC</div><div><div class="brand-name">OpenCPS</div><div class="brand-sub">GD-88 &amp; DB25-D programmer</div></div></div>
      <nav class="nav" aria-label="Main">
        <div class="nav-label">Radio</div>
        ${nav.slice(0, 3).map(([id, ic, label, count]) => `<a class="nav-item ${view === id ? 'active' : ''}" href="#${id}"><span class="ico">${icon(ic)}</span>${label}${count ? `<span class="nav-count">${count}</span>` : ''}</a>`).join('')}
        <div class="nav-label">DMR &amp; tools</div>
        ${nav.slice(3, 5).map(([id, ic, label, count]) => `<a class="nav-item ${view === id ? 'active' : ''}" href="#${id}"><span class="ico">${icon(ic)}</span>${label}${count ? `<span class="nav-count">${count}</span>` : ''}</a>`).join('')}
        <div class="nav-label">Configuration</div>
        ${nav.slice(5).map(([id, ic, label, count]) => `<a class="nav-item ${view === id ? 'active' : ''}" href="#${id}"><span class="ico">${icon(ic)}</span>${label}${count ? `<span class="nav-count">${count}</span>` : ''}</a>`).join('')}
      </nav>
      <div class="side-foot"><div class="side-card">
        <div class="row"><span class="status-dot ${dirty ? 'warn' : ''}"></span>${dirty ? 'Unsaved changes' : 'No unsaved changes'}</div>
        <div class="loaded">${esc(S.cp.source || 'New codeplug')}</div>
        <div class="sub">${S.cp.profile === 'db25d' ? 'Radioddity DB25-D' : 'Radioddity GD-88'} · ${S.cp.meta.pages || 0} pages</div>
      </div><div class="side-version"><span>OpenCPS ${esc(S.data.version)}</span><span>local</span></div></div>
    </aside>`;
  }
  function topbar(view) {
    const sub = {
      overview: 'Radio status, identity and quick actions',
      channels: 'Memory channels · pick a zone, then edit or add channels',
      zones: 'Banks of channels, in the order the radio shows them',
      dmr: 'Contacts, RX groups, scan lists and digital settings',
      repeaters: 'Find FM and DMR repeaters near an address and add them',
      settings: 'Radio behaviour, DMR options, APRS, buttons and menu entries',
    }[view];
    const dirty = S.cp.dirty;
    return `<header class="topbar">
      <div class="topbar-title"><div class="crumb">${S.cp.profile === 'db25d' ? 'DB25-D' : 'GD-88'} / ${VIEWS[view]}</div><h1>${VIEWS[view]}</h1><div class="small muted" style="margin-top:3px">${sub}</div></div>
      <div class="topbar-actions">
        <span class="save-state ${dirty ? 'dirty' : ''}"><span class="dot"></span>${dirty ? 'Unsaved changes' : 'No unsaved changes'}</span>
        <button type="button" class="btn ghost sm" data-action="new-open">${icon('plus')}<span class="long">New</span></button>
        <button type="button" class="btn ghost sm" data-action="open-open">${icon('folder')}<span class="long">Open</span></button>
        <button type="button" class="btn sm" data-action="save-open">${icon('save')}<span class="long">Save</span></button>
        <button type="button" class="btn primary sm" data-action="write-open">${icon('cable')}<span class="long">Write radio</span></button>
      </div>
    </header>`;
  }

  // -------------------------------------------------------------------------
  // Overview
  // -------------------------------------------------------------------------
  function viewOverview() {
    const cp = S.cp, meta = cp.meta, all = allChannels();
    const profileName = cp.profile === 'db25d' ? 'DB25-D' : 'GD-88';
    const ports = S.radio.ports || [];
    const cableText = ports.length ? ports[0].device : 'No cable found';
    const warnings = [];
    if (all.length > 4000) warnings.push('This codeplug has more than 4,000 channels; the radio cannot hold them.');
    if (cp.zones.length > 16) warnings.push(`This codeplug has ${cp.zones.length} zones. Radioddity's published limit is 16 zones; newer firmware may accept more, but check on your radio.`);
    const big = cp.zones.find((z) => z.channels.length > 250);
    if (big) warnings.push(`Zone “${esc(big.name)}” has ${big.channels.length} channels. Radioddity's published limit is 250 channels per zone; newer firmware may accept more.`);
    const info = [
      ['Model', meta.model || profileName], ['Firmware', meta.firmware || '—'], ['Firmware ID', meta.firmware_id || '—'],
      ['Frequency range', meta.range || '—'], ['Serial number', meta.serial || '—'], ['Updated', meta.updated || '—'],
      ['Memory size', `${meta.pages || 0} pages · ${fmt((meta.pages || 1) * 2048)} bytes`], ['Last backup', S.meta.backupName || '—'],
    ];
    const lastPort = S.radio.last_port || ports[0]?.device || '';
    return `
      ${warnings.map((w) => `<div class="warn-banner">${icon('alert')}<div>${w}</div></div>`).join('')}
      ${S.radio.needs_refresh ? `<div class="warn-banner info">${icon('info')}<div><b>Radio was just written.</b> It restarts by itself. Wait about 30 seconds before reading it again.</div></div>` : ''}
      <section class="hero">
        <div class="hero-main">
          <div class="eyebrow">${icon('radio')} ${profileName} codeplug · ${cp.dirty ? 'editing' : 'ready'}</div>
          <h2>${esc(cp.radio_name || 'Unnamed radio')} <span style="font-weight:500;color:#8fa099;font-size:.68em">· DMR ID ${fmt(cp.dmr_id)}</span></h2>
          <p>${esc(cp.source || 'New codeplug')}. Read the radio, change channels and DMR settings, then save a backup and write it back. Every write is checked with the radio's own checksum before you use it.</p>
          <div class="actions">
            <button type="button" class="btn primary" data-action="read-open">${icon('upload')} Read radio</button>
            <button type="button" class="btn dark" data-action="write-open">${icon('cable')} Write radio</button>
            <button type="button" class="btn" data-action="open-open">${icon('folder')} Open file</button>
            <button type="button" class="btn" data-action="save-open">${icon('save')} Save a copy</button>
          </div>
        </div>
        <div class="hero-side">
          <div class="label">Programming cable</div>
          <div style="display:flex;align-items:center;gap:8px;margin-top:9px;font-weight:650;font-size:13px"><span class="status-dot" style="width:8px;height:8px;border-radius:50%;background:${ports.length ? '#57c39c' : '#f0a72a'};display:inline-block"></span>${esc(cableText)}</div>
          <div class="hint">${ports.length ? esc(ports[0].description || 'Serial port detected') + '. ' : ''}GD-88: turn the radio on, leave it on a channel. DB25-D on the same layout. <b style="color:#d5ddd8">Read</b> before you write.</div>
          <div style="margin-top:12px"><span class="badge ${cp.dirty ? 'amber' : 'analog'}">${cp.dirty ? 'Unsaved edits in tool' : 'Tool matches last load'}</span></div>
        </div>
      </section>

      <section class="stats" aria-label="Codeplug summary">
        <div class="stat amber"><div class="num">${fmt(all.length)}</div><div class="lbl">Channels</div></div>
        <div class="stat green"><div class="num">${fmt(cp.zones.length)}</div><div class="lbl">Zones</div></div>
        <div class="stat blue"><div class="num">${fmt(cp.contacts.length)}</div><div class="lbl">Contacts</div></div>
        <div class="stat"><div class="num">${fmt(cp.rx_groups.length)}</div><div class="lbl">RX groups</div></div>
        <div class="stat"><div class="num">${fmt(cp.scan_lists.length)}</div><div class="lbl">Scan lists</div></div>
        <div class="stat"><div class="num">${fmt(meta.pages || 0)}</div><div class="lbl">Memory pages</div></div>
      </section>

      <div class="two-col">
        <div class="card">
          <div class="card-head"><div><h3>Radio identity</h3><div class="sub">Your name and DMR ID are sent with every digital transmission.</div></div><div class="spacer"></div>${helpDot('dmr_id')}</div>
          <div class="card-body">
            <div class="identity-grid">
              <div class="field"><label for="id-radio-name">Radio name</label><input type="text" id="id-radio-name" maxlength="16" value="${attr(cp.radio_name || '')}" placeholder="Shown on the radio"></div>
              <div class="field"><label for="id-dmr-id">DMR ID ${helpDot('dmr_id')}</label><input type="text" id="id-dmr-id" inputmode="numeric" value="${cp.dmr_id || 0}"></div>
            </div>
            <div style="margin-top:12px;display:flex;gap:8px;align-items:center"><button type="button" class="btn dark sm" data-action="identity-save">${icon('check')} Save identity</button><span class="small muted">Name: 16 characters · DMR ID: 0 to 16,777,215</span></div>
            <div class="section-title">This radio <span class="line"></span></div>
            <div class="info-grid">${info.map(([k, v]) => `<div class="k">${k}</div><div class="v">${esc(v)}</div>`).join('')}</div>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><div><h3>Where to next?</h3><div class="sub">The most used parts of the programmer.</div></div></div>
          <div class="card-body">
            <div class="quick-grid">
              <button type="button" class="quick-card" data-action="goto" data-view="channels"><span class="qico">${icon('list')}</span><span><b>Channels</b><span>Edit the grid, add MURS, GMRS, weather and calling blocks.</span></span></button>
              <button type="button" class="quick-card" data-action="goto" data-view="dmr"><span class="qico">${icon('users')}</span><span><b>DMR contacts &amp; lists</b><span>Talkgroups, own DMR IDs, RX groups, scan lists.</span></span></button>
              <button type="button" class="quick-card" data-action="goto" data-view="repeaters"><span class="qico">${icon('pin')}</span><span><b>Repeaters nearby</b><span>Search by address, pick repeaters, add them as channels.</span></span></button>
              <button type="button" class="quick-card" data-action="goto" data-view="settings"><span class="qico">${icon('sliders')}</span><span><b>Settings</b><span>Squelch, power, DMR behaviour, APRS, keys and menu entries.</span></span></button>
            </div>
            <div class="section-title">First time here? <span class="line"></span></div>
            <div class="help-content" style="font-size:12.5px">
              <p><b>1.</b> Connect the cable and turn the radio on, on a channel. <b>2.</b> Press <b>Read radio</b>; the tool saves a backup in <code>backups/</code>. <b>3.</b> Edit. <b>4.</b> Press <b>Save</b> to keep a copy and <b>Write radio</b> to send it. After a write, wait about 30 seconds before reading again.</p>
            </div>
            <div style="margin-top:8px"><button type="button" class="btn ghost sm" data-action="open-help" data-help="write_safety">${icon('help')} Read the writing safety notes</button></div>
          </div>
        </div>
      </div>`;
  }

  // -------------------------------------------------------------------------
  // Channels
  // -------------------------------------------------------------------------
  function viewChannels() {
    const zone = currentZone();
    const sel = S.selectedChannels;
    const selectedCount = sel.size;
    const total = totalChannels();
    const zones = S.cp.zones;
    const blockClass = { murs: '', gmrs: 'gmrs', weather: 'weather', calling_2m: 'calling', calling_440: 'calling' };
    const blockIcon = { murs: 'antenna', gmrs: 'radio', weather: 'sun', calling_2m: 'antenna', calling_440: 'antenna' };
    const rows = zone.channels.map((ch, idx) => {
      const active = sel.has(ch.uid);
      const con = ch.contact ? contactByUid(ch.contact)?.name : '';
      const isDig = ch.type !== 'analog';
      return `<tr data-uid="${ch.uid}" data-action="ch-toggle" class="${active ? 'selected' : ''}">
        <td class="col-check"><input type="checkbox" data-action="ch-toggle" data-uid="${ch.uid}" ${active ? 'checked' : ''} aria-label="Select ${attr(ch.name)}"></td>
        <td class="col-num">${idx + 1}</td>
        <td class="ch-name">${esc(ch.name)}</td>
        <td class="freq">${esc(ch.rx_mhz)}</td>
        <td class="freq ${ch.rx_mhz === ch.tx_mhz ? 'dim' : ''}">${esc(ch.tx_mhz)}</td>
        <td><span class="badge ${typeBadgeClass(ch.type)}">${esc(channelType(ch.type))}</span></td>
        <td>${toneText(ch, 'tx') ? `<span title="${attr('RX: ' + (toneText(ch, 'rx') || 'off'))}">${esc(toneText(ch, 'tx'))}</span>` : '<span class="dim">—</span>'}</td>
        <td>${isDig ? `<span class="mono">CC ${esc(ccText(ch))}</span>` : '<span class="dim">—</span>'}</td>
        <td>${isDig ? `<span class="badge ${ch.use_slots ? 'gray' : 'amber'}">${esc(slotText(ch))}</span>` : '<span class="dim">—</span>'}</td>
        <td>${ch.power === 'high' ? 'High' : 'Low'}</td>
        <td>${isDig && con ? esc(con) : '<span class="dim">—</span>'}</td>
        <td><div class="row-actions"><button type="button" class="btn icon sm ghost" data-action="ch-edit" data-uid="${ch.uid}" title="Edit channel" aria-label="Edit ${attr(ch.name)}">${icon('edit')}</button></div></td>
      </tr>`;
    }).join('');
    return `
      <div class="zone-bar" aria-label="Zones">
        ${zones.map((z) => `<button type="button" class="zone-pill ${z.uid === zone.uid ? 'active' : ''}" data-action="zone-select" data-zone="${z.uid}">${esc(z.name)} <span class="cnt">${z.channels.length}</span></button>`).join('')}
        <button type="button" class="zone-pill add" data-action="zone-add">${icon('plus')} New zone</button>
      </div>
      <div class="zone-summary"><span><b>${esc(zone.name)}</b> · ${zone.channels.length} channel${zone.channels.length === 1 ? '' : 's'}</span><span>${fmt(total)} of ${fmt(S.meta.limits.maxChannels)} channels in the radio</span>${S.clipboard.length ? `<span class="badge amber">${icon('clipboard')} Clipboard: ${S.clipboard.length}</span>` : ''}</div>
      ${total > 4000 || zones.length > 16 || zone.channels.length > 250 ? `<div class="warn-banner">${icon('alert')}<div>The radio's published layout is 16 zones × 250 channels. This codeplug is larger. Newer firmware may accept it; if the radio ignores a zone, reduce the size.</div></div>` : ''}
      <div class="channels-layout">
        <section class="card" aria-label="Channel grid">
          <div class="toolbar" style="padding:12px 14px 0;margin:0 0 8px">
            <span class="sel-count" id="ch-sel-count">${selectedCount ? `${selectedCount} selected` : 'Select channels to edit in bulk'}</span>
            <span class="sep"></span>
            <button type="button" class="btn sm" data-action="ch-add">${icon('plus')} Add channel</button>
            <button type="button" class="btn sm" data-ch-action="edit" data-action="ch-edit-selected" ${selectedCount === 1 ? '' : 'disabled'}>${icon('edit')} Edit</button>
            <span class="sep"></span>
            <button type="button" class="btn sm" data-ch-action="copy" data-action="ch-copy" ${selectedCount ? '' : 'disabled'}>${icon('copy')} Copy</button>
            <button type="button" class="btn sm" data-ch-action="paste" data-action="ch-paste" ${S.clipboard.length ? '' : 'disabled'}>${icon('clipboard')} Paste</button>
            <span class="sep"></span>
            <button type="button" class="btn sm" data-ch-action="up" data-action="ch-move" data-dir="up" ${selectedCount ? '' : 'disabled'}>${icon('up')} Move up</button>
            <button type="button" class="btn sm" data-ch-action="down" data-action="ch-move" data-dir="down" ${selectedCount ? '' : 'disabled'}>${icon('down')} Move down</button>
            <select id="ch-move-target" aria-label="Destination zone for selected channels"><option value="">Move to zone…</option>${zones.filter((z) => z.uid !== zone.uid).map((z) => `<option value="${z.uid}">${esc(z.name)}</option>`).join('')}</select>
            <button type="button" class="btn sm" data-ch-action="movezone" data-action="ch-move-zone" ${selectedCount ? '' : 'disabled'}>${icon('arrowright')} Move</button>
            <span class="sep"></span>
            <button type="button" class="btn sm danger" data-ch-action="delete" data-action="ch-delete" ${selectedCount ? '' : 'disabled'}>${icon('trash')} Delete</button>
          </div>
          <div class="table-wrap" id="channel-table-wrap">
            <table class="data-table" id="channel-table">
              <thead><tr><th class="col-check"><input type="checkbox" id="ch-select-all" data-action="ch-select-all" aria-label="Select all channels in this zone" ${zone.channels.length && selectedCount === zone.channels.length ? 'checked' : ''}></th><th class="col-num">#</th><th>Name</th><th>RX MHz</th><th>TX MHz</th><th>Type</th><th>TX tone</th><th>Color code</th><th>Time slots</th><th>Power</th><th>Contact</th><th></th></tr></thead>
              <tbody>${rows || `<tr><td colspan="12"><div class="empty-state"><h3>This zone has no channels</h3><p>Add a channel or paste from the clipboard.</p></div></td></tr>`}</tbody>
            </table>
          </div>
          <div class="table-foot"><span>Double-click a row to edit it. Click rows or checkboxes to select several.</span><span class="spacer"></span><span class="small muted">Channels are stored in this order; removed channels leave no gaps.</span></div>
        </section>

        <aside class="shortcut-rail" aria-label="Shortcut blocks">
          <div class="shortcut-head"><h3>Shortcut blocks</h3><p>Add a ready-made set of channels in one click. Each block goes into its own zone, or a zone you pick.</p><button type="button" class="btn ghost sm" data-action="open-help" data-help="shortcut_blocks" style="margin-top:6px">${icon('help')} How blocks work</button></div>
          ${S.meta.shortcuts.map((b) => `<div class="card shortcut-card ${blockClass[b.id] || ''}"><div class="top"><span class="sc-ico">${icon(blockIcon[b.id] || 'antenna')}</span><b>${esc(b.title)}</b><span class="badge gray">${esc(b.badge)}</span></div><p>${esc(b.description)}</p><button type="button" class="btn sm primary" data-action="shortcut-add" data-block="${b.id}">${icon('plus')} Add block</button></div>`).join('')}
          <div class="card shortcut-card"><div class="top"><span class="sc-ico" style="background:#eceae3;color:#5d5a50">${icon('file')}</span><b>CSV files</b></div><p>Move channel lists in and out as a spreadsheet. Export first to get the exact columns.</p><div class="btn-group"><button type="button" class="btn sm" data-action="ch-export">${icon('download')} Export</button><button type="button" class="btn sm" data-action="ch-import">${icon('upload')} Import</button></div></div>
        </aside>
      </div>`;
  }

  function updateChannelSelectionUI() {
    const zone = currentZone(); if (!zone) return;
    const sel = S.selectedChannels;
    $$('#channel-table tbody tr[data-uid]').forEach((tr) => {
      const on = sel.has(tr.dataset.uid); tr.classList.toggle('selected', on);
      const cb = tr.querySelector('input[type=checkbox]'); if (cb) cb.checked = on;
    });
    const all = zone.channels.length > 0 && sel.size === zone.channels.length;
    const sa = $('#ch-select-all'); if (sa) sa.checked = all;
    const sc = $('#ch-sel-count'); if (sc) sc.textContent = sel.size ? `${sel.size} selected` : 'Select channels to edit in bulk';
    $$('[data-ch-action]').forEach((b) => {
      const a = b.dataset.chAction;
      b.disabled = a === 'paste' ? S.clipboard.length === 0 : a === 'edit' ? sel.size !== 1 : sel.size === 0;
    });
    updateMoveTargetOptions();
  }
  function updateMoveTargetOptions() {
    const zone = currentZone(); const sel = $('#ch-move-target'); if (!zone || !sel) return;
    const current = sel.value;
    sel.innerHTML = `<option value="">Move to zone…</option>${S.cp.zones.filter((z) => z.uid !== zone.uid).map((z) => `<option value="${z.uid}">${esc(z.name)}</option>`).join('')}`;
    if (S.cp.zones.some((z) => z.uid === current && z.uid !== zone.uid)) sel.value = current;
  }

  function toneValueOptions(kind, current) {
    const vals = kind === 'ctcss' ? S.meta.tones.ctcss : kind === 'dcs' || kind === 'dcs_inv' ? S.meta.tones.dcs : [];
    let out = vals.map((v) => `<option value="${attr(v)}" ${String(v) === String(current) ? 'selected' : ''}>${esc(v)}${kind === 'ctcss' ? ' Hz' : ''}</option>`).join('');
    if (current && !vals.map(String).includes(String(current))) out = `<option value="${attr(current)}" selected>Stored value: ${esc(current)}</option>` + out;
    return out || '<option value="">—</option>';
  }
  function openChannelEditor(uid) {
    const zone = currentZone(); const idx = zone?.channels.findIndex((c) => c.uid === uid) ?? -1;
    if (idx < 0) { toast('Channel not found.', 'error'); return; }
    const ch = JSON.parse(JSON.stringify(zone.channels[idx]));
    const opt = (list, val) => list.map((o) => `<option value="${attr(o.value)}" ${String(o.value) === String(val) ? 'selected' : ''}>${esc(o.label)}</option>`).join('');
    const contactOpts = `<option value="">— None —</option>` + S.cp.contacts.map((c) => `<option value="${c.uid}" ${ch.contact === c.uid ? 'selected' : ''}>${esc(c.name)} · ${esc(c.type)} ${c.dmr_id}</option>`).join('');
    const rxOpts = `<option value="">— None —</option>` + S.cp.rx_groups.map((g) => `<option value="${g.uid}" ${ch.rx_group === g.uid ? 'selected' : ''}>${esc(g.name)} · ${g.members.length} member${g.members.length === 1 ? '' : 's'}</option>`).join('');
    const scanOpts = `<option value="">— None —</option>` + S.cp.scan_lists.map((s) => `<option value="${s.uid}" ${ch.scan_list === s.uid ? 'selected' : ''}>${esc(s.name)} · ${s.members.length} channel${s.members.length === 1 ? '' : 's'}</option>`).join('');
    const body = `<form id="ch-form"><div class="modal-body">
      <div class="form-section">Basics <span class="line"></span></div>
      <div class="form-grid">
        <div class="field"><label for="ch-name">Channel name ${helpDot('name')}</label><input type="text" id="ch-name" maxlength="10" required value="${attr(ch.name)}" autocomplete="off"></div>
        <div class="field"><label for="ch-type">Channel type ${helpDot('type')}</label><select id="ch-type">${opt(S.meta.tones.channelTypes, ch.type)}</select></div>
        <div class="field"><label for="ch-power">Transmit power ${helpDot('power')}</label><select id="ch-power"><option value="high" ${ch.power === 'high' ? 'selected' : ''}>High</option><option value="low" ${ch.power === 'low' ? 'selected' : ''}>Low</option></select></div>
        <div class="field"><label for="ch-bandwidth">Bandwidth ${helpDot('bandwidth')}</label><select id="ch-bandwidth"><option value="narrow" ${ch.bandwidth === 'narrow' ? 'selected' : ''}>Narrow (12.5 kHz)</option><option value="wide" ${ch.bandwidth === 'wide' ? 'selected' : ''}>Wide (25 kHz)</option></select></div>
        <div class="field full"><label class="check"><input type="checkbox" id="ch-rx-only" ${ch.rx_only ? 'checked' : ''}> Receive only ${helpDot('rx_only')}</label></div>
      </div>
      <div class="form-section">Frequencies <span class="line"></span>${helpDot('frequencies')}</div>
      <div class="form-grid">
        <div class="field"><label for="ch-rx">RX frequency (MHz)</label><input type="text" id="ch-rx" inputmode="decimal" required value="${attr(ch.rx_mhz)}" placeholder="147.2700"><div class="hint">Where the radio listens · 136–480 MHz</div></div>
        <div class="field"><label for="ch-tx">TX frequency (MHz)</label><input type="text" id="ch-tx" inputmode="decimal" required value="${attr(ch.tx_mhz)}" placeholder="147.8700"><div class="hint">Where the radio transmits · <button type="button" class="btn sm ghost" id="ch-tx-same" style="padding:1px 5px">TX = RX</button></div></div>
      </div>
      <div class="form-section">Analog tones <span class="line"></span>${helpDot('tone')}</div>
      <div class="form-grid">
        <div class="field"><label for="ch-rx-tone-kind">RX tone type</label><select id="ch-rx-tone-kind">${opt(S.meta.tones.types, ch.rx_tone_kind || 'off')}</select><select id="ch-rx-tone" aria-label="RX tone value" ${(!ch.rx_tone_kind || ch.rx_tone_kind === 'off') ? 'disabled' : ''}>${toneValueOptions(ch.rx_tone_kind, ch.rx_tone)}</select></div>
        <div class="field"><label for="ch-tx-tone-kind">TX tone type</label><select id="ch-tx-tone-kind">${opt(S.meta.tones.types, ch.tx_tone_kind || 'off')}</select><select id="ch-tx-tone" aria-label="TX tone value" ${(!ch.tx_tone_kind || ch.tx_tone_kind === 'off') ? 'disabled' : ''}>${toneValueOptions(ch.tx_tone_kind, ch.tx_tone)}</select></div>
      </div>
      <div class="form-section">DMR settings <span class="line"></span>${helpDot('dmr_overview')}</div>
      <div class="form-grid">
        <div class="field"><label for="ch-rx-cc">RX color code ${helpDot('cc')}</label><input type="number" id="ch-rx-cc" min="0" max="15" step="1" value="${ch.rx_color_code}"></div>
        <div class="field"><label for="ch-tx-cc">TX color code ${helpDot('cc')}</label><input type="number" id="ch-tx-cc" min="0" max="15" step="1" value="${ch.tx_color_code}"></div>
        <div class="field"><label for="ch-rx-slot">RX time slot ${helpDot('slot')}</label><select id="ch-rx-slot"><option value="1" ${ch.rx_slot !== 2 ? 'selected' : ''}>TS1</option><option value="2" ${ch.rx_slot === 2 ? 'selected' : ''}>TS2</option></select></div>
        <div class="field"><label for="ch-tx-slot">TX time slot ${helpDot('slot')}</label><select id="ch-tx-slot"><option value="1" ${ch.tx_slot !== 2 ? 'selected' : ''}>TS1</option><option value="2" ${ch.tx_slot === 2 ? 'selected' : ''}>TS2</option></select></div>
        <div class="field full"><label class="check"><input type="checkbox" id="ch-use-slots" ${ch.use_slots ? 'checked' : ''}> Use time slots ${helpDot('use_slots')} <span class="small muted" style="font-weight:400">— turn off for DMR simplex</span></label></div>
        <div class="field"><label for="ch-policy">Transmit when ${helpDot('policy')}</label><select id="ch-policy">${opt(S.meta.tones.policies, ch.tx_policy || 'always')}</select></div>
        <div class="field"><label for="ch-contact">Contact (talkgroup / radio) ${helpDot('contact')}</label><select id="ch-contact">${contactOpts}</select></div>
        <div class="field"><label for="ch-rx-group">RX group list ${helpDot('rx_group')}</label><select id="ch-rx-group">${rxOpts}</select></div>
        <div class="field"><label for="ch-scan-list">Scan list ${helpDot('scan_list')}</label><select id="ch-scan-list">${scanOpts}</select></div>
      </div>
      <div class="warn-banner info" style="margin:16px 0 0">${icon('info')}<div>Analog channels ignore the DMR fields. Set tones to <b>Off</b> for simplex FM.</div></div>
    </div>
    <div class="modal-foot"><div class="left">Changes take effect in the tool now; write to the radio when you are ready.</div>${cancelBtn}<button type="submit" class="btn primary" id="ch-save">${icon('check')} Save channel</button></div></form>`;
    openModal(modalShell({ title: `Edit channel · ${ch.name}`, sub: `${esc(zone.name)} · channel ${idx + 1} of ${zone.channels.length}`, ico: 'list', body, size: 'wide' }));
    const syncTone = (side) => {
      const kind = $(`#ch-${side}-tone-kind`).value; const sel = $(`#ch-${side}-tone`);
      sel.innerHTML = toneValueOptions(kind, ''); sel.disabled = kind === 'off';
      if (kind !== 'off' && sel.options.length) sel.selectedIndex = 0;
    };
    $('#ch-rx-tone-kind').addEventListener('change', () => syncTone('rx'));
    $('#ch-tx-tone-kind').addEventListener('change', () => syncTone('tx'));
    $('#ch-tx-same').addEventListener('click', () => { $('#ch-tx').value = $('#ch-rx').value; });
    $('#ch-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#ch-save'), async () => {
        const rxk = $('#ch-rx-tone-kind').value, txk = $('#ch-tx-tone-kind').value;
        const data = {
          ...ch, name: $('#ch-name').value.trim(), type: $('#ch-type').value, power: $('#ch-power').value, bandwidth: $('#ch-bandwidth').value,
          rx_only: $('#ch-rx-only').checked, rx_mhz: $('#ch-rx').value.trim(), tx_mhz: $('#ch-tx').value.trim(),
          rx_tone_kind: rxk, rx_tone: rxk === 'off' ? '' : $('#ch-rx-tone').value,
          tx_tone_kind: txk, tx_tone: txk === 'off' ? '' : $('#ch-tx-tone').value,
          rx_color_code: Number($('#ch-rx-cc').value), tx_color_code: Number($('#ch-tx-cc').value),
          rx_slot: Number($('#ch-rx-slot').value), tx_slot: Number($('#ch-tx-slot').value), use_slots: $('#ch-use-slots').checked,
          tx_policy: $('#ch-policy').value, contact: $('#ch-contact').value || null, rx_group: $('#ch-rx-group').value || null, scan_list: $('#ch-scan-list').value || null,
        };
        const res = await api('/api/channels/update', { channel: data });
        toast(res.message); closeModal(true); S.selectedChannels = new Set([...S.selectedChannels]); await refresh();
      });
    });
  }

  function openShortcutModal(blockId) {
    const b = S.meta.shortcuts.find((x) => x.id === blockId); if (!b) return;
    const rows = b.preview.map((p) => `<tr><td class="mono">${esc(p.name)}</td><td class="mono">${esc(p.rx_mhz)}</td><td class="mono">${esc(p.tx_mhz)}</td><td>${p.rx_only ? '<span class="badge amber">Receive only</span>' : 'Simplex'}</td></tr>`).join('');
    const more = b.count > b.preview.length ? `<div class="preview-more">… and ${b.count - b.preview.length} more channels.</div>` : '';
    const zones = S.cp.zones.map((z) => `<option value="${z.uid}">${esc(z.name)} (${z.channels.length} channels)</option>`).join('');
    const body = `<form id="sc-form"><div class="modal-body">
      <div class="help-content"><p>${esc(b.description)}</p></div>
      <div class="table-wrap" style="border:1px solid var(--line-soft);border-radius:12px;margin:10px 0 14px"><table class="preview-table"><thead><tr><th>Name</th><th>RX MHz</th><th>TX MHz</th><th>Mode</th></tr></thead><tbody>${rows}</tbody></table></div>${more}
      <div class="warn-banner" style="margin-bottom:14px">${icon('info')}<div>${esc(b.note)}</div></div>
      <div class="field"><label for="sc-target">Where should these ${b.count} channels go?</label><select id="sc-target"><option value="">New zone “${esc(b.zone)}” (or the next free similar name)</option>${zones}</select><div class="hint">Existing channels are not changed. Choosing an existing zone appends the block to the end of it.</div></div>
    </div><div class="modal-foot"><div class="left">You can edit or delete any channel after adding it.</div>${cancelBtn}<button type="submit" class="btn primary" id="sc-add">${icon('plus')} Add ${b.count} channel${b.count === 1 ? '' : 's'}</button></div></form>`;
    openModal(modalShell({ title: `Add shortcut block · ${b.title}`, sub: esc(b.badge), ico: 'antenna', body, size: '' }));
    $('#sc-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#sc-add'), async () => {
        const res = await api('/api/shortcuts/apply', { block_id: blockId, zone_uid: $('#sc-target').value || null });
        toast(res.message); closeModal(true); S.zoneUid = res.zone.uid; S.selectedChannels.clear(); await refresh();
      });
    });
  }

  // -------------------------------------------------------------------------
  // Zones
  // -------------------------------------------------------------------------
  function viewZones() {
    const zones = S.cp.zones;
    const warn = zones.length > 16 || zones.some((z) => z.channels.length > 250);
    return `
      ${warn ? `<div class="warn-banner">${icon('alert')}<div>Radioddity's published layout is 16 zones × 250 channels. This codeplug is larger; newer firmware may accept it, but check every zone on the radio after writing.</div></div>` : ''}
      <div class="card">
        <div class="card-head"><div><h3>Zones (channel banks)</h3><div class="sub">A zone is a bank of channels. Pick the zone on the radio, then turn the knob through its channels. ${helpDot('zones')}</div></div><div class="spacer"></div><button type="button" class="btn primary sm" data-action="zone-add">${icon('plus')} Add zone</button></div>
        <div class="card-body" style="padding-bottom:8px"><div class="info-grid" style="grid-template-columns:1fr 1fr;gap:10px"><div class="k" style="border:0;padding:0">Total: <b style="color:var(--ink)">${zones.length} zones · ${fmt(totalChannels())} channels</b></div><div class="k" style="border:0;padding:0;text-align:right">Radio order: top to bottom</div></div></div>
        <div class="zone-list">
          ${zones.map((z, i) => `<div class="zone-row">
            <div class="zone-index">${i + 1}</div>
            <div class="grow"><div class="zname">${esc(z.name)}</div><div class="zmeta">${z.channels.length} channel${z.channels.length === 1 ? '' : 's'}${z.channels.length ? ` · first: ${esc(z.channels[0].name)}` : ''}</div><div class="zone-bar-mini"><div style="width:${Math.min(100, Math.round(z.channels.length / 250 * 100))}%"></div></div></div>
            <div class="zmeta nowrap">${z.channels.length} / 250 typical</div>
            <div class="btn-group">
              <button type="button" class="btn sm" data-action="goto-zone-channels" data-zone="${z.uid}">${icon('list')} Channels</button>
              <button type="button" class="btn sm ghost" data-action="zone-rename" data-uid="${z.uid}" title="Rename zone">${icon('edit')}</button>
              <button type="button" class="btn sm ghost" data-action="zone-move" data-uid="${z.uid}" data-dir="up" ${i === 0 ? 'disabled' : ''} title="Move up" aria-label="Move up">${icon('up')}</button>
              <button type="button" class="btn sm ghost" data-action="zone-move" data-uid="${z.uid}" data-dir="down" ${i === zones.length - 1 ? 'disabled' : ''} title="Move down" aria-label="Move down">${icon('down')}</button>
              <button type="button" class="btn sm ghost danger" data-action="zone-delete" data-uid="${z.uid}" ${zones.length === 1 ? 'disabled' : ''} title="Delete zone" aria-label="Delete zone">${icon('trash')}</button>
            </div>
          </div>`).join('')}
        </div>
      </div>
      <div class="warn-banner info" style="margin-top:14px">${icon('info')}<div>Want to move a channel to another zone? Open <b>Channels</b>, select it, choose a zone under <b>Move to zone…</b> and press <b>Move</b>.</div></div>`;
  }
  function openZoneModal(uid = null) {
    const zone = uid ? S.cp.zones.find((z) => z.uid === uid) : null;
    const body = `<form id="zone-form"><div class="modal-body"><div class="field"><label for="zone-name">Zone name ${helpDot('zones')}</label><input type="text" id="zone-name" maxlength="10" required value="${attr(zone ? zone.name : '')}" placeholder="e.g. GMRS"><div class="hint">Up to 10 characters, plain ASCII. This is what the radio shows in its zone list.</div></div>${zone ? '' : '<div class="warn-banner info" style="margin:14px 0 0">' + icon('info') + '<div>The new zone starts with one analog channel (<b>CH 1</b> at 144.000 MHz) so it is valid on the radio. Edit or replace it afterwards.</div></div>'}</div><div class="modal-foot">${cancelBtn}<button type="submit" class="btn primary" id="zone-save">${icon('check')} ${zone ? 'Rename zone' : 'Add zone'}</button></div></form>`;
    openModal(modalShell({ title: zone ? 'Rename zone' : 'Add zone', sub: zone ? 'The channels in the zone are not changed.' : 'A zone is a bank of channels on the radio.', ico: 'layers', body, size: 'slim' }));
    $('#zone-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#zone-save'), async () => {
        const name = $('#zone-name').value.trim();
        const res = zone ? await api('/api/zones/update', { uid, name }) : await api('/api/zones/add', { name });
        toast(res.message); closeModal(true); if (res.uid) { S.zoneUid = res.uid; S.selectedChannels.clear(); } await refresh();
      });
    });
  }

  // -------------------------------------------------------------------------
  // DMR
  // -------------------------------------------------------------------------
  function viewDmr() {
    const tab = S.contactTab; const cp = S.cp;
    const usedBy = (cu) => {
      const ch = allChannels().filter((c) => c.contact === cu).length;
      const gr = cp.rx_groups.filter((g) => g.members.includes(cu)).length;
      return { ch, gr };
    };
    let content = '';
    if (tab === 'contacts') {
      const q = S.contactQuery.trim().toLowerCase();
      const rows = cp.contacts.map((c, i) => {
        const active = S.selectedContacts.has(c.uid); const use = usedBy(c.uid);
        const hay = `${c.name} ${c.dmr_id} ${c.type}`.toLowerCase();
        return `<tr data-contact-uid="${c.uid}" data-action="contact-toggle" data-search="${attr(hay)}" class="${active ? 'selected' : ''}" ${q && !hay.includes(q) ? 'style="display:none"' : ''}>
          <td class="col-check"><input type="checkbox" data-action="contact-toggle" data-uid="${c.uid}" ${active ? 'checked' : ''} aria-label="Select ${attr(c.name)}"></td>
          <td class="col-num">${i + 1}</td><td class="ch-name">${esc(c.name)}</td><td class="mono">${c.dmr_id}</td>
          <td><span class="badge ${c.type === 'group' ? 'dmr' : c.type === 'private' ? 'mixed' : 'amber'}">${c.type === 'group' ? 'Group · talkgroup' : c.type === 'private' ? 'Private · radio' : 'All call'}</span></td>
          <td>${use.ch || use.gr ? `<span class="small muted">${use.ch} channel${use.ch === 1 ? '' : 's'}${use.gr ? ` · ${use.gr} RX group${use.gr === 1 ? '' : 's'}` : ''}</span>` : '<span class="dim">Not used</span>'}</td>
          <td><div class="row-actions"><button type="button" class="btn icon sm ghost" data-action="contact-edit" data-uid="${c.uid}" title="Edit contact" aria-label="Edit ${attr(c.name)}">${icon('edit')}</button></div></td></tr>`;
      }).join('');
      content = `<div class="info-cards"><div class="info-card"><h4>${icon('users')} Contacts — who you call</h4><p>Talkgroups (group), individual radios (private) and all-call. Channels and RX groups point to contacts by their position, so the tool updates them when you reorder or delete a contact.</p></div><div class="info-card"><h4>${icon('antenna')} Color code &amp; time slot live on the channel</h4><p>Open a digital channel in the grid to set its color code, RX/TX time slots and transmit contact. ${helpDot('dmr_overview')}</p></div><div class="info-card"><h4>${icon('help')} New to DMR?</h4><p>Read “How DMR pieces fit together” first, then create one talkgroup and one hotspot channel before building a large codeplug.</p></div></div>
        <div class="card"><div class="toolbar" style="padding:12px 14px 0;margin:0 0 8px">
          <input type="search" id="contact-search" class="input" style="width:210px" placeholder="Search name, DMR ID or type…" value="${attr(S.contactQuery)}" aria-label="Search contacts">
          <span class="sep"></span>
          <button type="button" class="btn sm primary" data-action="contact-add">${icon('plus')} Add contact</button>
          <button type="button" class="btn sm" data-action="contact-edit-selected" ${S.selectedContacts.size === 1 ? '' : 'disabled'}>${icon('edit')} Edit</button>
          <button type="button" class="btn sm danger" data-action="contact-delete" ${S.selectedContacts.size ? '' : 'disabled'}>${icon('trash')} Delete${S.selectedContacts.size ? ` (${S.selectedContacts.size})` : ''}</button>
          <span class="sep"></span>
          <button type="button" class="btn sm" data-action="contacts-export">${icon('download')} Export CSV</button>
          <button type="button" class="btn sm" data-action="contacts-import">${icon('upload')} Import CSV</button>
          <span class="spacer"></span><span class="small muted">${cp.contacts.length} contacts · max ${S.meta.limits.maxContacts} in codeplug</span>
        </div>
        <div class="table-wrap"><table class="data-table" id="contact-table"><thead><tr><th class="col-check"><input type="checkbox" data-action="contact-select-all" aria-label="Select all shown contacts" ${cp.contacts.length && S.selectedContacts.size === cp.contacts.length ? 'checked' : ''}></th><th class="col-num">#</th><th>Name</th><th>DMR ID</th><th>Type</th><th>Used by</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
        <div class="table-foot"><span>Double-click a contact to edit it. Contacts are stored in this order; DMR IDs may repeat, for example one talkgroup number with two names.</span></div></div>`;
    } else if (tab === 'rx_groups' || tab === 'scan_lists') {
      const kind = tab; const isRx = kind === 'rx_groups'; const items = cp[kind];
      const rows = items.map((g, i) => {
        const chips = isRx
          ? g.members.slice(0, 7).map((u) => `<span class="chip">${esc(contactByUid(u)?.name || '?')}</span>`).join('') + (g.members.length > 7 ? `<span class="chip">+${g.members.length - 7} more</span>` : '')
          : g.members.slice(0, 7).map((u) => { const z = cp.zones.find((zz) => zz.channels.some((c) => c.uid === u)); const c = z?.channels.find((cc) => cc.uid === u); return `<span class="chip">${esc((z?.name || '?') + ' · ' + (c?.name || '?'))}</span>`; }).join('') + (g.members.length > 7 ? `<span class="chip">+${g.members.length - 7} more</span>` : '');
        const extra = isRx ? `${g.members.length} / 100 contacts` : `${g.members.length} / 50 channels · ${g.tx_mode === 'current' ? 'TX on current channel' : g.tx_mode === 'last' ? 'TX on last used' : 'TX on chosen channel'}${g.talk_back ? ' · talk back' : ''}`;
        return `<tr><td class="col-num">${i + 1}</td><td class="ch-name">${esc(g.name)}</td><td style="white-space:normal"><div class="member-chips">${chips || '<span class="dim">No members yet</span>'}</div></td><td class="small muted nowrap">${extra}</td><td><div class="row-actions"><button type="button" class="btn sm" data-action="list-edit" data-kind="${kind}" data-uid="${g.uid}">${icon('edit')} Edit</button><button type="button" class="btn icon sm ghost" data-action="list-move" data-kind="${kind}" data-uid="${g.uid}" data-dir="up" ${i === 0 ? 'disabled' : ''} title="Move up" aria-label="Move up">${icon('up')}</button><button type="button" class="btn icon sm ghost" data-action="list-move" data-kind="${kind}" data-uid="${g.uid}" data-dir="down" ${i === items.length - 1 ? 'disabled' : ''} title="Move down" aria-label="Move down">${icon('down')}</button><button type="button" class="btn icon sm ghost danger" data-action="list-delete" data-kind="${kind}" data-uid="${g.uid}" title="Delete list" aria-label="Delete ${attr(g.name)}">${icon('trash')}</button></div></td></tr>`;
      }).join('');
      content = `<div class="info-cards"><div class="info-card"><h4>${icon('users')} ${isRx ? 'RX group lists' : 'Scan lists'}</h4><p>${isRx ? 'Choose the contacts a digital channel listens for. A channel picks its RX group in the channel editor.' : 'Choose channels the radio steps through during scan. A channel picks its scan list in the channel editor.'} ${helpDot(isRx ? 'rx_groups' : 'scan_lists')}</p></div><div class="info-card"><h4>${icon('info')} Order matters less here</h4><p>Channels refer to a list by its place. If you move or delete a list, the tool updates every channel that uses it, so links do not break.</p></div><div class="info-card"><h4>${icon('antenna')} Limits</h4><p>${isRx ? 'Each RX group holds up to 100 contacts.' : 'Each scan list holds up to 50 channels.'} To reorder members inside a list, open Edit and use the small arrows.</p></div></div>
        <div class="card"><div class="toolbar" style="padding:12px 14px 0;margin:0 0 8px"><button type="button" class="btn sm primary" data-action="list-add" data-kind="${kind}">${icon('plus')} Add ${isRx ? 'RX group' : 'scan list'}</button><span class="spacer"></span><span class="small muted">${items.length} ${isRx ? 'RX group' : 'scan list'}${items.length === 1 ? '' : 's'} · up to 250 places</span></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th class="col-num">#</th><th>Name</th><th>Members</th><th>Details</th><th></th></tr></thead><tbody>${rows || `<tr><td colspan="5"><div class="empty-state"><div class="eico">${icon(isRx ? 'users' : 'list')}</div><h3>No ${isRx ? 'RX groups' : 'scan lists'} yet</h3><p>Create one, then choose it on a channel in the Channels editor.</p></div></td></tr>`}</tbody></table></div></div>`;
    } else {
      content = `<div class="info-cards">
        <div class="info-card"><h4>${icon('antenna')} Color code ${helpDot('cc')}</h4><p>A number from 0 to 15 that separates DMR systems on one frequency. Most repeaters use CC 1. Set RX and TX color codes per channel.</p></div>
        <div class="info-card"><h4>${icon('layers')} Time slots ${helpDot('slot')}</h4><p>TS1 and TS2 let a repeater carry two conversations at once. For direct DMR simplex, turn off <b>Use time slots</b> on the channel.</p></div>
        <div class="info-card"><h4>${icon('users')} Talkgroups ${helpDot('contact')}</h4><p>Talkgroups are group contacts: 9 = Local, 91 = Worldwide, 3100 = USA on many networks. Add them under Contacts, then select one on the channel.</p></div>
        <div class="info-card"><h4>${icon('sliders')} DMR call settings</h4><p>Group and private call hang time, DTMF, remote control, GPS, digital APRS and voice encryption level are on the DMR tab of Settings.</p></div>
        <div class="info-card"><h4>${icon('users')} RX groups ${helpDot('rx_group')}</h4><p>Lists of talkgroups a channel listens for. Assign one to each digital channel under DMR settings in the channel editor.</p></div>
        <div class="info-card"><h4>${icon('list')} Scan lists ${helpDot('scan_list')}</h4><p>Lists of channels for scan, with talk-back and what PTT does while scanning. Assign one to each channel you want scanned.</p></div>
      </div>
      <div class="card"><div class="card-head"><div><h3>Digital settings are in the Settings tab</h3><div class="sub">Color codes and time slots are channel fields. The DMR tab of Settings holds call behaviour, DTMF, remote functions, GPS, digital APRS and encryption.</div></div><div class="spacer"></div><button type="button" class="btn primary" data-action="dmr-open-settings">${icon('sliders')} Open DMR settings</button></div><div class="card-body"><div class="help-content"><div class="example"><b>Quick hotspot recipe:</b> Contact <code>TG 9 Local</code> (group, DMR ID 9) → RX group <code>Hotspot</code> with your talkgroups → channel at 434.000 MHz, digital, CC 1, RX/TX TS 2, Use time slots on, contact TG 9 Local, RX group Hotspot, transmit when Always.</div></div></div></div>`;
    }
    return `<div class="tabs" role="tablist">
        <button type="button" class="tab ${tab === 'contacts' ? 'active' : ''}" data-action="dmr-tab" data-tab="contacts">${icon('users')} Contacts <span class="cnt">${cp.contacts.length}</span></button>
        <button type="button" class="tab ${tab === 'rx_groups' ? 'active' : ''}" data-action="dmr-tab" data-tab="rx_groups">${icon('layers')} RX groups <span class="cnt">${cp.rx_groups.length}</span></button>
        <button type="button" class="tab ${tab === 'scan_lists' ? 'active' : ''}" data-action="dmr-tab" data-tab="scan_lists">${icon('list')} Scan lists <span class="cnt">${cp.scan_lists.length}</span></button>
        <button type="button" class="tab ${tab === 'overview' ? 'active' : ''}" data-action="dmr-tab" data-tab="overview">${icon('help')} DMR guide</button>
      </div>${content}`;
  }

  function updateContactSelectionUI() {
    const sel = S.selectedContacts;
    $$('#contact-table tbody tr[data-contact-uid]').forEach((tr) => {
      const on = sel.has(tr.dataset.contactUid); tr.classList.toggle('selected', on);
      const cb = tr.querySelector('input[type=checkbox]'); if (cb) cb.checked = on;
    });
    // Re-render toolbar buttons counts by a light DOM patch.
    const editBtn = $('[data-action="contact-edit-selected"]'); if (editBtn) editBtn.disabled = sel.size !== 1;
    const delBtn = $('[data-action="contact-delete"]'); if (delBtn) { delBtn.disabled = sel.size === 0; delBtn.innerHTML = `${icon('trash')} Delete${sel.size ? ` (${sel.size})` : ''}`; }
    const all = $('#contact-table th input[type=checkbox]'); if (all) all.checked = S.cp.contacts.length > 0 && sel.size === S.cp.contacts.length;
  }
  function openContactEditor(uid = null) {
    const c = uid ? contactByUid(uid) : null; if (uid && !c) return;
    const body = `<form id="ct-form"><div class="modal-body"><div class="form-grid">
      <div class="field full"><label for="ct-name">Contact name ${helpDot('contacts')}</label><input type="text" id="ct-name" maxlength="10" required value="${attr(c ? c.name : '')}" placeholder="e.g. TG 9 Local"><div class="hint">Up to 10 characters. This is what the radio shows for the talkgroup or radio.</div></div>
      <div class="field"><label for="ct-dmr">DMR ID ${helpDot('contact')}</label><input type="text" id="ct-dmr" inputmode="numeric" required value="${c ? c.dmr_id : 9}"><div class="hint">Talkgroup number, or a radio's DMR ID · 1 to 16,777,215</div></div>
      <div class="field"><label for="ct-type">Type ${helpDot('contacts')}</label><select id="ct-type">${S.meta.tones.contactTypes.map((o) => `<option value="${o.value}" ${(c ? c.type : 'group') === o.value ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}</select><div class="hint">Use Group for talkgroups, Private for one radio.</div></div>
    </div><div class="warn-banner info" style="margin-top:16px">${icon('info')}<div>A channel uses this contact as its <b>transmit contact</b>. If you rename it, channels keep pointing to it and show the new name.</div></div></div>
    <div class="modal-foot">${cancelBtn}<button type="submit" class="btn primary" id="ct-save">${icon('check')} Save contact</button></div></form>`;
    openModal(modalShell({ title: c ? `Edit contact · ${c.name}` : 'Add contact', sub: 'Talkgroups and radios your DMR channels can call.', ico: 'users', body, size: '' }));
    $('#ct-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#ct-save'), async () => {
        const data = { uid, name: $('#ct-name').value.trim(), dmr_id: Number($('#ct-dmr').value.trim()), type: $('#ct-type').value };
        if (!c) {
          // Create first, then apply the entered values.
          const added = await api('/api/contacts/add', {});
          await api('/api/contacts/update', { contact: { ...data, uid: added.uid } });
        } else {
          await api('/api/contacts/update', { contact: data });
        }
        toast(`Saved contact '${data.name}'.`); closeModal(true); await refresh();
      });
    });
  }
  function openListEditor(kind, uid = null) {
    const isRx = kind === 'rx_groups'; const pool = isRx ? S.cp.contacts : allChannels();
    let item = uid ? S.cp[kind].find((x) => x.uid === uid) : null;
    const isNew = !item;
    const list = item || (isRx ? { uid: null, name: '', members: [] } : { uid: null, name: '', members: [], talk_back: true, tx_mode: 'current', tx_channel: null });
    let members = [...(list.members || [])];
    const cap = isRx ? 100 : 50;
    const labelOf = (u) => {
      if (isRx) return { label: contactByUid(u)?.name || '(missing contact)', meta: contactByUid(u) ? `DMR ID ${contactByUid(u).dmr_id}` : '' };
      const z = S.cp.zones.find((zz) => zz.channels.some((c) => c.uid === u)); const c = z?.channels.find((cc) => cc.uid === u);
      return { label: c ? `${z.name} · ${c.name}` : '(missing channel)', meta: c ? `${c.rx_mhz} MHz · ${channelType(c.type)}` : '' };
    };
    const scanFields = isRx ? '' : `<div class="form-grid" style="margin-top:14px">
      <div class="field"><label for="tl-txmode">Transmit on ${helpDot('scan_lists')}</label><select id="tl-txmode"><option value="current" ${list.tx_mode === 'current' ? 'selected' : ''}>Current channel</option><option value="last" ${list.tx_mode === 'last' ? 'selected' : ''}>Last used channel</option><option value="chosen" ${list.tx_mode === 'chosen' ? 'selected' : ''}>Chosen channel</option></select></div>
      <div class="field"><label for="tl-txchannel">Chosen channel</label><select id="tl-txchannel" ${list.tx_mode === 'chosen' ? '' : 'disabled'}><option value="">— Choose a channel —</option>${allChannels().map((c) => { const z = S.cp.zones.find((zz) => zz.channels.includes(c)); return `<option value="${c.uid}" ${list.tx_channel === c.uid ? 'selected' : ''}>${esc(z.name)} · ${esc(c.name)}</option>`; }).join('')}</select></div>
      <div class="field full"><label class="check"><input type="checkbox" id="tl-talkback" ${list.talk_back ? 'checked' : ''}> Talk back — PTT replies on the channel where scan stopped</label></div>
    </div>`;
    const body = `<form id="tl-form"><div class="modal-body">
      <div class="field"><label for="tl-name">${isRx ? 'RX group name' : 'Scan list name'} ${helpDot(isRx ? 'rx_groups' : 'scan_lists')}</label><input type="text" id="tl-name" maxlength="10" required value="${attr(list.name || '')}" placeholder="${isRx ? 'e.g. Hotspot TS2' : 'e.g. All channels'}"><div class="hint">Up to 10 characters. This name appears in the channel editor.</div></div>
      ${scanFields}
      <div class="form-section">Members <span class="line"></span><span class="small muted" style="text-transform:none;letter-spacing:0;font-weight:500" id="tl-count"></span></div>
      <div class="transfer">
        <div class="transfer-panel"><div class="tp-head"><span>Available ${isRx ? 'contacts' : 'channels'}</span><span class="spacer"></span><span id="tl-avail-count" class="small faint"></span></div><div class="tp-search"><input type="search" id="tl-search" placeholder="Filter…" aria-label="Filter available items"></div><div class="transfer-list" id="tl-avail"></div></div>
        <div class="transfer-panel"><div class="tp-head"><span>In this ${isRx ? 'group' : 'list'}</span><span class="spacer"></span><span class="small faint">arrows change order</span></div><div class="transfer-list" id="tl-members" style="padding-top:8px"></div></div>
      </div>
      <div class="btn-group" style="margin-top:10px"><button type="button" class="btn sm primary" id="tl-add">Add selected →</button><button type="button" class="btn sm" id="tl-remove">← Remove selected</button></div>
      <div class="hint" style="margin-top:6px">A ${isRx ? 'contact' : 'channel'} can be in this list once. ${isRx ? 'Max 100 members.' : 'Max 50 members.'}</div>
    </div><div class="modal-foot">${cancelBtn}<button type="submit" class="btn primary" id="tl-save">${icon('check')} Save ${isRx ? 'RX group' : 'scan list'}</button></div></form>`;
    openModal(modalShell({ title: isNew ? `Add ${isRx ? 'RX group' : 'scan list'}` : `Edit ${isRx ? 'RX group' : 'scan list'} · ${list.name}`, sub: isRx ? 'Pick the contacts this group listens for.' : 'Pick the channels to scan and what PTT does.', ico: isRx ? 'layers' : 'list', body, size: 'wide' }));
    if (!isRx) {
      $('#tl-txmode').addEventListener('change', () => { $('#tl-txchannel').disabled = $('#tl-txmode').value !== 'chosen'; });
    }
    const search = $('#tl-search');
    const availByUid = new Map(pool.map((x) => [x.uid, x]));
    function drawAvail() {
      const q = search.value.trim().toLowerCase();
      const avail = pool.filter((x) => !members.includes(x.uid) && (!q || (labelOf(x.uid).label + ' ' + labelOf(x.uid).meta).toLowerCase().includes(q)));
      $('#tl-avail-count').textContent = `${pool.length - members.length} available`;
      $('#tl-avail').innerHTML = avail.length ? avail.map((x) => { const l = labelOf(x.uid); return `<label class="transfer-item"><input type="checkbox" data-avail="${x.uid}"><span>${esc(l.label)}</span><span class="meta">${esc(l.meta)}</span></label>`; }).join('') : `<div class="transfer-empty">${pool.length === members.length ? 'Everything is already in this list.' : 'No matches.'}</div>`;
      $('#tl-add').disabled = !avail.length || members.length >= cap;
    }
    function drawMembers() {
      $('#tl-count').textContent = `${members.length} of ${cap} members`;
      $('#tl-members').innerHTML = members.length ? members.map((u, i) => { const l = labelOf(u); return `<div class="transfer-item" style="cursor:default"><input type="checkbox" data-member="${u}" aria-label="Select ${attr(l.label)}"><span>${esc(l.label)}</span><span class="meta">${esc(l.meta)}</span><span class="order-btns"><button type="button" data-move-up="${u}" ${i === 0 ? 'disabled' : ''} title="Move up" aria-label="Move up">▲</button><button type="button" data-move-down="${u}" ${i === members.length - 1 ? 'disabled' : ''} title="Move down" aria-label="Move down">▼</button></span></div>`; }).join('') : `<div class="transfer-empty">No members yet. Select items on the left and press “Add selected”.</div>`;
      $('#tl-remove').disabled = members.length === 0;
    }
    search.addEventListener('input', drawAvail);
    $('#tl-add').addEventListener('click', () => {
      const chosen = $$('#tl-avail input[data-avail]:checked').map((cb) => cb.dataset.avail);
      for (const u of chosen) { if (members.length >= cap) break; if (!members.includes(u)) members.push(u); }
      if (chosen.length && members.length >= cap && chosen.length > 0) toast(`The list can hold at most ${cap} members.`, 'warn');
      drawAvail(); drawMembers();
    });
    $('#tl-remove').addEventListener('click', () => {
      const drop = new Set($$('#tl-members input[data-member]:checked').map((cb) => cb.dataset.member));
      members = members.filter((u) => !drop.has(u)); drawAvail(); drawMembers();
    });
    $('#tl-members').addEventListener('click', (e) => {
      const up = e.target.closest('[data-move-up]'); const dn = e.target.closest('[data-move-down]');
      if (up) { const i = members.indexOf(up.dataset.moveUp); if (i > 0) { [members[i - 1], members[i]] = [members[i], members[i - 1]]; drawMembers(); } }
      if (dn) { const i = members.indexOf(dn.dataset.moveDown); if (i >= 0 && i < members.length - 1) { [members[i + 1], members[i]] = [members[i], members[i + 1]]; drawMembers(); } }
    });
    drawAvail(); drawMembers();
    $('#tl-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#tl-save'), async () => {
        let res;
        if (isNew) {
          const added = await api('/api/lists/add', { kind });
          const payload = { uid: added.uid, name: $('#tl-name').value.trim(), members };
          if (!isRx) Object.assign(payload, { talk_back: $('#tl-talkback').checked, tx_mode: $('#tl-txmode').value, tx_channel: $('#tl-txmode').value === 'chosen' ? ($('#tl-txchannel').value || null) : null });
          res = await api('/api/lists/update', { kind, item: payload });
        } else {
          const payload = { uid, name: $('#tl-name').value.trim(), members };
          if (!isRx) Object.assign(payload, { talk_back: $('#tl-talkback').checked, tx_mode: $('#tl-txmode').value, tx_channel: $('#tl-txmode').value === 'chosen' ? ($('#tl-txchannel').value || null) : null });
          res = await api('/api/lists/update', { kind, item: payload });
        }
        toast(res.message); closeModal(true); await refresh();
      });
    });
  }

  // -------------------------------------------------------------------------
  // Repeaters
  // -------------------------------------------------------------------------
  function viewRepeaters() {
    const q = S.repQuery, res = S.repResult;
    const targetOpts = `<option value="">New zone “Repeaters”</option>` + S.cp.zones.map((z) => `<option value="${z.uid}" ${S.repTarget === z.uid ? 'selected' : ''}>${esc(z.name)} (${z.channels.length})</option>`).join('');
    let resultsHtml = `<div class="empty-state"><div class="eico">${icon('pin')}</div><h3>Find repeaters near you</h3><p>Enter a street address, city, ZIP/postcode or latitude,longitude, choose a radius, and press <b>Find repeaters</b>. Only FM and DMR repeaters can be added to this radio.</p></div>`;
    if (res) {
      if (!res.results.length) {
        resultsHtml = `<div class="empty-state"><div class="eico">${icon('search')}</div><h3>No repeaters found within ${esc(res.radius_km)} km</h3><p>Try a wider radius, switch the filter to “All modes”, or check the address near <b>${esc(res.place.label)}</b>.</p></div>`;
      } else {
        const rows = res.results.map((r) => {
          const checked = S.repSelected.has(r.id);
          const modes = r.modes.map((m) => `<span class="badge ${m === 'DMR' ? 'dmr' : m === 'FM' ? 'analog' : 'gray'}">${m}</span>`).join(' ') || `<span class="badge gray">${esc(r.mode.trim() || 'unknown')}</span>`;
          const modeCell = r.can_add ? modes : `${modes}<div class="small faint" style="margin-top:2px">Not supported by this radio</div>`;
          let info = '—';
          if (r.can_add) {
            const bits = [];
            if (r.modes.includes('FM')) bits.push(r.tone ? `Tone ${esc(r.tone)} Hz` : 'No tone listed');
            if (r.modes.includes('DMR')) bits.push(`CC ${r.color_code}${r.dmr_cc_known ? '' : ' (assumed)'}`);
            info = bits.join(' · ');
          }
          return `<tr data-rep-id="${attr(r.id)}" data-action="${r.can_add ? 'rep-toggle' : ''}" data-uid="${attr(r.id)}" class="${checked ? 'selected' : ''}" style="${r.can_add ? '' : 'cursor:default;opacity:.72'}">
            <td class="col-check"><input type="checkbox" data-action="rep-toggle" data-uid="${attr(r.id)}" ${checked ? 'checked' : ''} ${r.can_add ? '' : 'disabled'} aria-label="Select ${attr(r.callsign)}"></td>
            <td><b>${esc(r.callsign)}</b>${r.operational ? '' : ' <span class="badge red">Off air?</span>'}</td>
            <td class="mono nowrap">${r.distance_mi.toFixed(1)} mi <span class="dim">· ${r.distance_km.toFixed(1)} km</span></td>
            <td>${modeCell}</td>
            <td class="freq">${esc(r.frequency_mhz)}</td>
            <td class="freq">${esc(r.tx_mhz || '—')} <span class="dim">(${esc(r.offset_mhz)})</span></td>
            <td>${info}</td>
            <td class="small muted" style="white-space:normal;min-width:140px;max-width:230px">${esc(r.city)}</td>
            <td class="small muted" style="white-space:normal;min-width:170px;max-width:280px">${esc(r.notes || r.restriction || '')}</td>
          </tr>`;
        }).join('');
        const selCount = S.repSelected.size;
        resultsHtml = `
          <div class="place-line">${icon('pin')} <b>${fmt(res.total)}</b> repeater${res.total === 1 ? '' : 's'} within ${esc(Math.round(res.radius_km * 10) / 10)} km (${esc(Math.round(res.radius_km * 0.621371))} mi) of <b>${esc(res.place.label)}</b>${res.total > res.results.length ? ` · showing the nearest ${res.results.length}` : ''}</div>
          <div class="rep-actions">
            <span class="small muted"><b id="rep-sel-count">${selCount}</b> selected</span>
            <span class="sep" style="width:1px;height:22px;background:var(--line)"></span>
            <label for="rep-target" class="small muted">Add to</label>
            <select id="rep-target" aria-label="Zone for added repeater channels">${targetOpts}</select>
            <button type="button" class="btn primary sm" id="rep-add" data-action="rep-add" ${selCount ? '' : 'disabled'}>${icon('plus')} Add selected as channels</button>
            <span class="spacer"></span>
            <label class="check small"><input type="checkbox" id="rep-select-all" data-action="rep-select-all" ${selCount > 0 && selCount === res.results.filter((r) => r.can_add).length ? 'checked' : ''}> Select all supported</label>
          </div>
          <div class="card"><div class="table-wrap"><table class="data-table" id="rep-table"><thead><tr><th class="col-check"></th><th>Callsign</th><th>Distance</th><th>Modes</th><th>RX MHz</th><th>TX MHz (offset)</th><th>Tone / CC</th><th>City</th><th>Notes</th></tr></thead><tbody>${rows}</tbody></table></div>
          <div class="table-foot"><span>${esc(res.note || '')} Source: ${esc(res.source)}. Distances are straight-line from the search point.</span></div></div>`;
      }
    }
    return `
      <div class="card search-card">
        <div class="search-row">
          <div class="field address"><label for="rep-address">Address, city, ZIP/postcode or latitude,longitude ${helpDot('repeaters')}</label><input type="text" id="rep-address" value="${attr(q.address)}" placeholder="e.g. Raleigh, NC  ·  or  35.7804, -78.6391" autocomplete="off"></div>
          <div class="field radius"><label for="rep-radius">Radius</label><input type="number" id="rep-radius" min="1" max="600" step="1" value="${attr(q.radius)}"></div>
          <div class="field unit"><label for="rep-unit">Unit</label><select id="rep-unit"><option value="mi" ${q.unit === 'mi' ? 'selected' : ''}>miles</option><option value="km" ${q.unit === 'km' ? 'selected' : ''}>km</option></select></div>
          <div class="field mode"><label for="rep-modes">Show</label><select id="rep-modes"><option value="addable" ${q.modes === 'addable' ? 'selected' : ''}>FM + DMR (usable)</option><option value="all" ${q.modes === 'all' ? 'selected' : ''}>All modes</option><option value="fm" ${q.modes === 'fm' ? 'selected' : ''}>FM only</option><option value="dmr" ${q.modes === 'dmr' ? 'selected' : ''}>DMR only</option></select></div>
          <button type="button" class="btn primary" id="rep-search-btn" data-action="rep-search">${icon('search')} Find repeaters</button>
        </div>
        <div class="rep-note">Addresses are looked up with OpenStreetMap. Repeater listings come from the free HearHam directory and are cached for a week. Internet is needed for a new search.</div>
      </div>
      ${resultsHtml}`;
  }
  function updateRepeaterSelectionUI() {
    const res = S.repResult; if (!res) return;
    const sel = S.repSelected;
    $$('#rep-table tbody tr[data-rep-id]').forEach((tr) => {
      const on = sel.has(tr.dataset.repId); tr.classList.toggle('selected', on);
      const cb = tr.querySelector('input[type=checkbox]'); if (cb) cb.checked = on;
    });
    const n = $('#rep-sel-count'); if (n) n.textContent = String(sel.size);
    const btn = $('#rep-add'); if (btn) btn.disabled = sel.size === 0;
    const all = $('#rep-select-all'); const supported = res.results.filter((r) => r.can_add);
    if (all) all.checked = supported.length > 0 && sel.size === supported.length;
  }
  async function doRepeaterSearch() {
    const address = $('#rep-address').value.trim();
    if (!address && !location.hash.includes('lat=')) { toast('Enter an address, city, postal code or latitude,longitude.', 'warn'); $('#rep-address').focus(); return; }
    const radiusInput = Number($('#rep-radius').value) || 50; const unit = $('#rep-unit').value; const modes = $('#rep-modes').value;
    S.repQuery = { address, radius: radiusInput, unit, modes };
    localStorage.setItem('opencps.address', address); localStorage.setItem('opencps.radius', String(radiusInput)); localStorage.setItem('opencps.unit', unit); localStorage.setItem('opencps.modes', modes);
    const btn = $('#rep-search-btn'); const old = btn.innerHTML; btn.disabled = true; btn.innerHTML = 'Searching…';
    try {
      const res = await api('/api/repeaters/search', { address, radius_km: unit === 'mi' ? radiusInput * 1.60934 : radiusInput, modes, limit: 120 });
      S.repResult = res; S.repSelected = new Set(); render();
    } catch (e) { toast(e.message, 'error'); if (document.body.contains(btn)) { btn.disabled = false; btn.innerHTML = old; } }
  }
  async function doRepeaterAdd() {
    const btn = $('#rep-add'); if (!btn || S.repSelected.size === 0) return;
    const items = S.repResult.results.filter((r) => S.repSelected.has(r.id) && r.can_add);
    if (!items.length) { toast('Select at least one supported repeater.', 'warn'); return; }
    const target = $('#rep-target')?.value || '';
    withButton(btn, async () => {
      const res = await api('/api/repeaters/add', { items, zone_uid: target || null, zone_name: 'Repeaters' });
      S.repSelected = new Set(); S.zoneUid = res.zone.uid; S.selectedChannels.clear();
      toast(res.message + (res.warnings && res.warnings.length ? ' ' + res.warnings.join(' ') : ''), res.warnings && res.warnings.length ? 'warn' : 'ok', 9000);
      await refresh();
    });
  }

  // -------------------------------------------------------------------------
  // Settings
  // -------------------------------------------------------------------------
  function settingControl(d) {
    const cur = d.id in S.settingsDraft ? S.settingsDraft[d.id] : (S.cp.settings[d.id] ?? (d.kind === 'text' ? '' : 0));
    if (d.kind === 'flag') return `<label class="switch" title="${attr(d.label)}"><input type="checkbox" data-setting="${d.id}" ${Number(cur) ? 'checked' : ''}><span class="track"></span></label>`;
    if (d.kind === 'bits' || d.kind === 'masked') {
      const opts = [...d.options]; if (!opts.some((o) => String(o.value) === String(cur))) opts.unshift({ value: cur, label: `Stored value (${cur})` });
      return `<select data-setting="${d.id}">${opts.map((o) => `<option value="${attr(o.value)}" ${String(o.value) === String(cur) ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}</select>`;
    }
    if (d.kind === 'number') return `<input type="number" data-setting="${d.id}" min="${d.min}" max="${d.max}" step="1" value="${attr(cur)}"><span class="unit">${esc(d.unit || '')}</span>`;
    if (d.kind === 'degrees') return `<input type="number" data-setting="${d.id}" min="${d.min}" max="${d.max}" step="0.00001" value="${attr(cur)}"><span class="unit">°</span>`;
    if (d.kind === 'channel') {
      const val = cur == null ? '' : cur;
      const opts = [`<option value="current" ${val === 'current' ? 'selected' : ''}>Current channel</option>`];
      if (d.id === 'gps_channel') opts.push(`<option value="" ${val === '' ? 'selected' : ''}>Off</option>`);
      for (const z of S.cp.zones) for (const c of z.channels) opts.push(`<option value="${c.uid}" ${val === c.uid ? 'selected' : ''}>${esc(z.name)} · ${esc(c.name)}</option>`);
      if (val && val !== 'current' && !allChannels().some((c) => c.uid === val)) opts.push(`<option value="${attr(val)}" selected>Stored value (channel no longer exists)</option>`);
      return `<select data-setting="${d.id}">${opts.join('')}</select>`;
    }
    return `<input type="text" data-setting="${d.id}" maxlength="${d.maxLen || 255}" value="${attr(cur)}" ${d.id === 'aprs_frequency' ? 'inputmode="decimal" placeholder="144.390"' : ''}>`;
  }
  function updatesPanel() {
    const u = S.update; const status = u?.status || 'idle';
    const current = S.data.version;
    const busy = ['checking', 'downloading', 'installing', 'restarting'].includes(status);
    const hasUpdate = !!u?.update_available && status === 'update_available';
    const dirty = !!S.cp.dirty;
    const radioBusy = !!(S.radio?.job && S.radio.job.status === 'running');
    const statusText = u?.message || 'Press Check for updates to look for a new release.';
    const cls = status === 'error' ? 'err' : status === 'update_available' ? 'avail' : (status === 'up_to_date' || status === 'done') ? 'ok' : '';
    const statusIcon = status === 'error' ? 'alert' : busy ? 'refresh' : status === 'update_available' ? 'download' : 'check';
    let checked = 'Not yet';
    if (u?.checked_at) { const d = new Date(u.checked_at); if (!Number.isNaN(d.getTime())) checked = d.toLocaleString(); }
    let blockReason = '';
    if (hasUpdate && dirty) {
      blockReason = `<div class="warn-banner">${icon('alert')}<div><b>You have unsaved codeplug changes.</b> Save your codeplug first. Installing an update restarts OpenCPS and reloads your latest saved backup.</div></div>`;
    } else if (hasUpdate && radioBusy) {
      blockReason = `<div class="warn-banner">${icon('alert')}<div><b>A radio transfer is in progress.</b> Wait for it to finish before installing an update.</div></div>`;
    }
    const notes = u?.notes ? `<div class="update-notes-wrap"><div class="update-notes-title">What is new in v${esc(u.latest_version)}</div><div class="release-notes">${esc(u.notes)}</div></div>` : '';
    const link = u?.release_url ? `<a class="btn ghost sm" href="${attr(u.release_url)}" target="_blank" rel="noopener">${icon('arrowright')} View release on GitHub</a>` : '';
    return `<div class="card update-card">
      <div class="card-head"><div><h3>Software updates ${helpDot('updates')}</h3><div class="sub">OpenCPS checks the public releases on GitHub and can install the newest version.</div></div><div class="spacer"></div><span class="badge ${hasUpdate ? 'amber' : 'gray'}">Installed v${esc(current)}</span></div>
      <div class="card-body">
        <div class="update-grid">
          <div class="update-stat"><div class="k">Installed version</div><div class="v">v${esc(current)}</div></div>
          <div class="update-stat"><div class="k">Latest release</div><div class="v">${u?.latest_version ? 'v' + esc(u.latest_version) : '—'}</div></div>
          <div class="update-stat"><div class="k">Last checked</div><div class="v small">${esc(checked)}</div></div>
        </div>
        ${blockReason}
        <div class="update-status ${cls}">${icon(statusIcon)}<div style="flex:1;min-width:0"><div class="update-msg">${esc(statusText)}</div>${busy && status !== 'restarting' ? '<div class="progress indeterminate" style="margin-top:9px"><div></div></div>' : ''}${u?.backup && (status === 'restarting' || status === 'done') ? `<div class="small muted" style="margin-top:4px;overflow-wrap:anywhere">Rollback copy: <code>${esc(u.backup)}</code></div>` : ''}</div></div>
        ${notes}
        <div class="update-actions">
          <button type="button" class="btn" data-action="update-check" ${busy ? 'disabled' : ''}>${icon('refresh')} Check for updates</button>
          ${hasUpdate ? `<button type="button" class="btn primary" data-action="update-install" ${(dirty || radioBusy) ? 'disabled' : ''}>${icon('download')} Download and install v${esc(u.latest_version)}</button>` : ''}
          ${link}
        </div>
        <div class="update-hint">The update replaces program files only. Radio backups, saved codeplugs and data are kept. OpenCPS restarts by itself. A copy of the replaced program files is saved in <code>data/update-backups/</code>. Internet access to GitHub is needed.</div>
      </div>
    </div>`;
  }
  function viewSettings() {
    const tabs = ['radio', 'dmr', 'aprs', 'buttons', 'other', 'menu', 'updates']; const active = S.settingsTab;
    const groups = S.meta.settings.tabs.filter((g) => g.tab === active);
    const counts = { radio: 0, dmr: 0, aprs: 0, buttons: 0, other: 0, menu: 0 };
    for (const g of S.meta.settings.tabs) counts[g.tab] += g.items.length;
    const labels = { radio: 'Radio', dmr: 'DMR', aprs: 'APRS', buttons: 'Buttons', other: 'Other', menu: 'Menu', updates: 'Updates' };
    const tabHtml = `<div class="tabs" role="tablist">${tabs.map((t) => `<button type="button" class="tab ${active === t ? 'active' : ''}" data-action="settings-tab" data-tab="${t}">${labels[t]} ${t === 'updates' ? (S.update?.update_available ? '<span class="cnt">1</span>' : '') : `<span class="cnt">${counts[t]}</span>`}</button>`).join('')}</div>`;
    if (active === 'updates') return `${tabHtml}${updatesPanel()}`;
    return `${tabHtml}
      <div class="warn-banner info">${icon('info')}<div>These settings are written to the radio together with channels and contacts. Change a field, then press <b>Save changes</b> at the bottom. A <span class="badge amber">check on radio</span> note means the meaning of that field is less certain.</div></div>
      <div class="settings-layout">
        ${groups.map((g) => `<section class="card setting-group">
          <div class="setting-group-head"><div><h3>${esc(g.label)}</h3><p>${esc(g.help || '')}</p></div></div>
          ${g.items.map((d) => `<div class="setting-row" data-setting-row="${d.id}">
            <div class="slabel">${esc(d.label)} ${d.help ? `<button type="button" class="help-dot" data-action="open-setting-help" data-id="${d.id}" title="Explain: ${attr(d.label)}" aria-label="Explain ${attr(d.label)}">?</button>` : ''}${d.certain === false ? '<span class="certainty">check on radio</span>' : ''}</div>
            <div class="scontrol">${settingControl(d)}</div>
          </div>`).join('')}
        </section>`).join('')}
      </div>
      <div class="settings-bar hidden" id="settings-bar"><div class="txt"><b id="settings-count">0</b> unsaved setting change(s)</div><div class="spacer"></div><button type="button" class="btn ghost sm" data-action="settings-discard">Discard</button><button type="button" class="btn primary sm" data-action="settings-save">${icon('check')} Save changes</button></div>`;
  }
  function updateSettingsUI() {
    const n = Object.keys(S.settingsDraft).length;
    const bar = $('#settings-bar'); if (!bar) return;
    bar.classList.toggle('hidden', n === 0);
    $('#settings-count').textContent = String(n);
    $$('.setting-row[data-setting-row]').forEach((row) => row.classList.toggle('changed', row.dataset.settingRow in S.settingsDraft));
  }
  function onSettingChange(el) {
    const d = S.settingById[el.dataset.setting]; if (!d) return;
    let val;
    if (d.kind === 'flag') val = el.checked ? 1 : 0;
    else if (d.kind === 'number' || d.kind === 'degrees') val = el.value === '' ? 0 : Number(el.value);
    else if (d.kind === 'bits' || d.kind === 'masked') val = Number(el.value);
    else if (d.kind === 'channel') val = el.value === '' ? null : el.value;
    else val = el.value;
    const orig = S.cp.settings[d.id] ?? (d.kind === 'text' ? '' : d.kind === 'channel' ? null : 0);
    const same = (d.kind === 'number' || d.kind === 'degrees') ? Number(orig) === Number(val) : (d.kind === 'flag' || d.kind === 'bits' || d.kind === 'masked') ? Number(orig) === Number(val) : String(orig ?? '') === String(val ?? '');
    if (same) delete S.settingsDraft[d.id]; else S.settingsDraft[d.id] = val;
    updateSettingsUI();
  }
  async function saveSettingsDraft() {
    const values = { ...S.settingsDraft }; if (!Object.keys(values).length) return;
    const btn = $('[data-action="settings-save"]');
    const run = async () => {
      const res = await api('/api/settings', { values });
      S.settingsDraft = {}; toast(res.message); await refresh();
    };
        if (btn) await withButton(btn, run); else await run();
  }

  // -------------------------------------------------------------------------
  // Software updates
  // -------------------------------------------------------------------------
  function rerenderUpdates() {
    if (currentView() === 'settings' && S.settingsTab === 'updates') render();
  }
  async function checkForUpdates() {
    if (S.update && ['checking', 'downloading', 'installing', 'restarting'].includes(S.update.status)) return;
    if (S.updateTimer) { clearTimeout(S.updateTimer); S.updateTimer = null; }
    S.update = { status: 'checking', current_version: S.data.version, message: 'Checking GitHub for the latest release…' };
    rerenderUpdates();
    try { S.update = await api('/api/update/check', {}); }
    catch (e) { S.update = { status: 'error', current_version: S.data.version, message: e.message, error: e.message }; }
    rerenderUpdates();
  }
  async function installUpdate() {
    const u = S.update; if (!u || u.status !== 'update_available' || !u.update_available) return;
    const target = u.latest_version; S.updateTarget = target;
    S.update = { ...u, status: 'checking', message: 'Starting update…' };
    rerenderUpdates();
    try { S.update = await api('/api/update/install', {}); }
    catch (e) { S.update = u; S.updateTarget = ''; toast(e.message, 'error'); rerenderUpdates(); return; }
    rerenderUpdates(); pollUpdateStatus();
  }
  function pollUpdateStatus() {
    if (S.updateTimer) clearTimeout(S.updateTimer);
    const tick = async () => {
      let st;
      try { st = await apiGet('/api/update/status'); }
      catch (e) {
        if (S.updateTarget) { waitForRestart(S.updateTarget); return; }
        S.updateTimer = setTimeout(tick, 900); return;
      }
      S.update = st;
      rerenderUpdates();
      if (st.status === 'restarting') { waitForRestart(st.latest_version || st.installed_version || S.updateTarget); return; }
      if (['checking', 'downloading', 'installing'].includes(st.status)) { S.updateTimer = setTimeout(tick, 600); return; }
      if (st.status === 'error') { S.updateTarget = ''; toast(st.message, 'error', 10000); return; }
      if (S.updateTarget && (st.status === 'idle' || st.status === 'done')) { waitForRestart(S.updateTarget); return; }
    };
    S.updateTimer = setTimeout(tick, 350);
  }
  function waitForRestart(expected) {
    const tag = String(expected || '').replace(/^v/i, '');
    const started = Date.now();
    if (S.updateTimer) { clearTimeout(S.updateTimer); S.updateTimer = null; }
    if (S.updateWaitTimer) clearTimeout(S.updateWaitTimer);
    S.update = { ...(S.update || {}), status: 'restarting', message: `Update installed. Waiting for OpenCPS v${tag} to restart…`, latest_version: tag, update_available: false };
    rerenderUpdates();
    const tick = async () => {
      try {
        const res = await fetch('/api/state', { cache: 'no-store' });
        if (res.ok) {
          const json = await res.json();
          if (json.ok && json.data && String(json.data.version || '').replace(/^v/i, '') === tag) {
            S.updateTarget = ''; S.updateWaitTimer = null; S.update = null;
            toast(`Updated to v${tag}. Reloading…`, 'ok', 5000);
            location.reload(); return;
          }
        }
      } catch (e) { /* server is between restarts */ }
      if (Date.now() - started > 60000) {
        S.updateTarget = '';
        S.update = { ...(S.update || {}), status: 'error', message: 'OpenCPS did not come back with the new version. Stop the server and start it again by hand.' };
        rerenderUpdates(); return;
      }
      S.updateWaitTimer = setTimeout(tick, 800);
    };
    tick();
  }


  // -------------------------------------------------------------------------
  // CSV, files, radio jobs
  // -------------------------------------------------------------------------
  function openCsvImport(kind) {
    const isCh = kind === 'channels';
    const body = `<form id="csv-form"><div class="modal-body">
      <label class="file-drop" for="csv-file"><input type="file" id="csv-file" accept=".csv,text/csv"><b>${icon('upload')} Choose a CSV file</b><span>${isCh ? 'One row per channel. Unknown columns are ignored.' : 'Columns: id, name, dmr_id, type — or RadioID.net style RADIO_ID, CALLSIGN.'}</span></label>
      <div class="file-picked" id="csv-picked"></div>
      <div class="sep-or">or paste CSV text</div>
      <textarea id="csv-text" class="code" placeholder="${isCh ? 'zone,position,channel_number,name,rx_mhz,tx_mhz,…' : 'id,name,dmr_id,type\n1,TG 9 Local,9,group'}"></textarea>
      <div class="field" style="margin-top:12px"><label>Import mode</label>
        <label class="check"><input type="radio" name="csv-mode" value="append" checked> Append — add to existing zones with the same name, or create new zones / contacts</label>
        <label class="check" style="margin-top:4px"><input type="radio" name="csv-mode" value="replace"> <span style="color:var(--red);font-weight:600">Replace</span> — ${isCh ? 'delete every existing zone and channel first' : 'replace all existing contacts first'}</label>
      </div>
      <div class="warn-banner" style="margin-top:14px">${icon('alert')}<div>Import only changes the codeplug in this tool, not the radio. Check the <b>Channels</b> grid and press <b>Write radio</b> when you are ready. “Replace” cannot be undone except by reloading your backup.</div></div>
    </div><div class="modal-foot">${cancelBtn}<button type="submit" class="btn primary" id="csv-go">${icon('upload')} Import ${isCh ? 'channels' : 'contacts'}</button></div></form>`;
    openModal(modalShell({ title: `Import ${isCh ? 'channels' : 'contacts'} from CSV`, sub: isCh ? 'Load a spreadsheet export of channels.' : 'Load talkgroups from a CSV file.', ico: 'upload', body, size: '' }));
    $('#csv-file').addEventListener('change', async () => {
      const f = $('#csv-file').files[0]; if (!f) return;
      if (f.size > 8 * 1024 * 1024) { toast('CSV file is too large (max 8 MB).', 'error'); $('#csv-file').value = ''; return; }
      $('#csv-text').value = await f.text(); $('#csv-picked').textContent = `Loaded ${f.name} (${fmt(f.size)} bytes)`;
    });
    $('#csv-form').addEventListener('submit', (e) => {
      e.preventDefault(); const text = $('#csv-text').value; if (!text.trim()) { toast('Choose a CSV file or paste CSV text first.', 'warn'); return; }
      withButton($('#csv-go'), async () => {
        const mode = $('input[name="csv-mode"]:checked').value;
        const res = await api('/api/csv/import', { kind, text, mode });
        toast(res.message, 'ok', 8000); closeModal(true); await refresh();
      });
    });
    $('#csv-file').addEventListener('click', (e) => { e.stopPropagation(); });
  }
  function download(path) { const a = document.createElement('a'); a.href = path; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); }

  function openSaveModal() {
    const cp = S.cp; const baseName = (cp.radio_name || 'radio').replace(/[^A-Za-z0-9_-]+/g, '_') || 'radio';
    const body = `<form id="save-form"><div class="modal-body">
      <div class="field"><label>Format</label>
        <label class="check" style="align-items:flex-start"><input type="radio" name="save-format" value="bin" checked><span><b>Radio image (.bin)</b><br><span class="small muted">The radio's memory exactly as it is sent. Use this as your known-good backup. It can be read by other GD-88/DB25-D tools too.</span></span></label>
        <label class="check" style="align-items:flex-start;margin-top:9px"><input type="radio" name="save-format" value="json"><span><b>OpenCPS project (.json)</b><br><span class="small muted">Editable project with the source image inside, so unknown radio data is kept. Open it here later; not for the radio itself.</span></span></label>
      </div>
      <div class="field" style="margin-top:14px"><label for="save-name">File name</label><input type="text" id="save-name" value="${attr(baseName + '-codeplug.bin')}" autocomplete="off"><div class="hint">Saved on this computer in the project's <code>saved/</code> folder. The page shows the full path when done.</div></div>
      ${helpDot('write_safety')} <span class="small muted">About backups and writing safely</span>
    </div><div class="modal-foot">${cancelBtn}<button type="submit" class="btn primary" id="save-go">${icon('save')} Save to disk</button></div></form>`;
    openModal(modalShell({ title: 'Save a copy', sub: 'Pick a format and a file name. Nothing is written to the radio.', ico: 'save', body, size: '' }));
    $$('input[name="save-format"]').forEach((r) => r.addEventListener('change', () => {
      const ext = r.value === 'bin' ? '.bin' : '.opencps.json';
      const f = $('#save-name'); const stem = f.value.replace(/(\.opencps)?\.json$/i, '').replace(/\.bin$/i, '');
      f.value = stem + (r.value === 'bin' ? '-codeplug.bin' : '.opencps.json');
    }));
    $('#save-form').addEventListener('submit', (e) => {
      e.preventDefault();
      withButton($('#save-go'), async () => {
        const format = $('input[name="save-format"]:checked').value; const filename = $('#save-name').value.trim();
        const res = await api('/api/save', { filename, format });
        S.cp.dirty = false; await refresh();
        $('#modal-root').innerHTML = modalShell({ title: 'Saved', ico: 'check', size: 'slim', body: `<div class="modal-body"><div class="help-content"><p><b>${esc(res.filename)}</b> was saved.</p><p class="small muted" style="overflow-wrap:anywhere">${esc(res.path)}</p><p>Size: ${fmt(res.size)} bytes. ${format === 'bin' ? 'Keep this file as your backup; it is the radio memory as it was sent.' : 'Open it later with Open file to continue editing.'}</p></div></div>`, foot: `<button type="button" class="btn primary" data-action="modal-close">Done</button>` });
      });
    });
  }
  function fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error('Could not read the file.'));
      reader.onload = () => {
        const bytes = new Uint8Array(reader.result); let binary = ''; const chunk = 0x8000;
        for (let i = 0; i < bytes.length; i += chunk) binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
        resolve(btoa(binary));
      };
      reader.readAsArrayBuffer(file);
    });
  }
  function openOpenModal() {
    let picked = null; let b64 = '';
    const body = `<div class="modal-body">
      <div class="warn-banner">${icon('alert')}<div>Opening a file replaces the codeplug in this tool. ${S.cp.dirty ? '<b>You have unsaved changes.</b> Save a copy first if you need them.' : ''} The radio itself is not changed.</div></div>
      <label class="file-drop" for="open-file"><input type="file" id="open-file" accept=".bin,.json,.rfproj,application/json"><b>${icon('folder')} Choose a .bin image or .json project</b><span>Drag the file onto this box or click to browse</span></label>
      <div class="file-picked" id="open-picked"></div>
      <div class="help-content small muted" style="margin-top:12px"><p><b>.bin</b> — a radio memory image read by this or another GD-88/DB25-D tool. <b>.json</b> — an OpenCPS project saved from this tool.</p></div>
    </div><div class="modal-foot">${cancelBtn}<button type="button" class="btn primary" id="open-go" disabled>${icon('folder')} Open file</button></div>`;
    openModal(modalShell({ title: 'Open a file', sub: 'Load a radio image or a saved project from this computer.', ico: 'folder', body, size: '' }));
    const drop = $('.file-drop', $('#modal-root'));
    $('#open-file').addEventListener('change', async () => {
      const f = $('#open-file').files[0]; if (!f) return;
      if (f.size > 25 * 1024 * 1024) { toast('That file is too large (max 25 MB).', 'error'); return; }
      picked = f.name; b64 = await fileToBase64(f);
      $('#open-picked').textContent = `Selected: ${f.name} (${fmt(f.size)} bytes)`; $('#open-go').disabled = false;
    });
    ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.style.borderColor = 'var(--amber-2)'; }));
    ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.style.borderColor = ''; }));
    drop.addEventListener('drop', async (e) => {
      const f = e.dataTransfer?.files?.[0]; if (!f) return;
      picked = f.name; b64 = await fileToBase64(f); $('#open-picked').textContent = `Selected: ${f.name} (${fmt(f.size)} bytes)`; $('#open-go').disabled = false;
    });
    $('#open-go').addEventListener('click', (e) => withButton(e.currentTarget, async () => {
      if (!picked) return;
      const res = await api('/api/open', { filename: picked, data_base64: b64 });
      closeModal(true); toast(res.message, 'ok', 8000); S.selectedChannels.clear(); S.contactTab = 'contacts'; await refresh();
    }));
  }
  function openNewModal() {
    const body = `<div class="modal-body">
      <div class="warn-banner">${icon('alert')}<div>This starts a new, nearly empty codeplug in the tool. ${S.cp.dirty ? '<b>You have unsaved changes.</b> Save a copy first if you need them.' : ''} Nothing is written to the radio until you press Write radio.</div></div>
      <div class="field"><label>Radio model</label>
        <label class="check" style="align-items:flex-start"><input type="radio" name="new-profile" value="gd88" checked><span><b>Radioddity GD-88</b> (handheld) <span class="small muted">— 136–480 MHz, 7 W / 2.5 W</span></span></label>
        <label class="check" style="align-items:flex-start;margin-top:8px"><input type="radio" name="new-profile" value="db25d"><span><b>Radioddity DB25-D</b> (mobile companion) <span class="small muted">— 136–480 MHz, 20 W / 5 W</span></span></label>
      </div>
      <div class="help-content small muted" style="margin-top:12px"><p>Both radios use the same codeplug layout. The new codeplug starts with zone <b>Zone 1</b>, an analog channel and a DMR channel with contact <b>TG 9 Local</b>.</p></div>
    </div><div class="modal-foot">${cancelBtn}<button type="button" class="btn primary" id="new-go">${icon('plus')} Create new codeplug</button></div>`;
    openModal(modalShell({ title: 'Start a new codeplug', sub: 'Plan a codeplug without a radio connected.', ico: 'plus', body, size: 'slim' }));
    $('#new-go').addEventListener('click', (e) => withButton(e.currentTarget, async () => {
      const res = await api('/api/new', { profile: $('input[name="new-profile"]:checked').value });
      closeModal(true); toast(res.message); S.selectedChannels.clear(); S.contactTab = 'contacts'; await refresh(); location.hash = '#overview';
    }));
  }

  function jobAreaHtml(job) {
    if (!job) return '';
    const pct = job.total ? Math.min(100, Math.round(job.done / job.total * 100)) : 0;
    const running = job.status === 'running'; const cls = job.status === 'error' ? 'err' : job.status === 'done' ? 'ok' : '';
    return `<div class="progress-wrap"><div class="progress ${running && !job.total ? 'indeterminate' : ''}"><div style="width:${pct}%"></div></div><div class="job-msg ${cls}">${icon(job.status === 'error' ? 'alert' : job.status === 'done' ? 'check' : 'refresh')}<span>${esc(job.message || '')}</span></div>${job.total ? `<div class="small muted" style="margin-top:6px">Page ${fmt(job.done)} of ${fmt(job.total)} · ${pct}%</div>` : ''}</div>`;
  }
  function updateJobArea(job) { const a = $('#job-area'); if (a) a.innerHTML = jobAreaHtml(job); const sub = $('#job-sub'); if (sub) sub.textContent = job.message || ''; }
  function portOptions(selected) {
    const ports = S.radio.ports || []; const list = ports.map((p) => ({ value: p.device, label: p.label }));
    if (selected && !list.some((p) => p.value === selected)) list.unshift({ value: selected, label: selected });
    const fallback = ['/dev/ttyUSB0', '/dev/ttyUSB1', '/dev/ttyACM0'];
    for (const f of fallback) if (!list.some((p) => p.value === f)) list.push({ value: f, label: `${f} (type manually if needed)` });
    return list.map((p) => `<option value="${attr(p.value)}" ${p.value === selected ? 'selected' : ''}>${esc(p.label)}</option>`).join('');
  }
  function pollModalJob() {
    S.jobTimer = setTimeout(async () => {
      try {
        const { job } = await apiGet('/api/job');
        if (!job) return;
        updateJobArea(job);
        if (job.status === 'running') { pollModalJob(); return; }
        S.modalJobRunning = false; const kind = S.modalJobKind;
        if (job.status === 'done') {
          await refresh();
          const foot = $('#job-foot'); if (foot) foot.innerHTML = `<button type="button" class="btn primary" data-action="modal-close">${kind === 'read' ? 'Continue' : 'Close'}</button>`;
          const start = $('#job-start'); if (start) start.remove();
          if (kind === 'read') {
            toast(`Radio read: ${job.result.backupName} saved in backups/.`, 'ok', 8000);
          } else {
            toast('Write complete. The radio restarts now; wait about 30 seconds before reading again.', 'ok', 10000);
          }
        } else { S.modalJobRunning = false; const start = $('#job-start'); if (start) { start.disabled = false; start.innerHTML = kind === 'read' ? `${icon('refresh')} Try reading again` : `${icon('cable')} Start writing`; } }
      } catch (e) { S.jobTimer = setTimeout(pollModalJob, 900); }
    }, 350);
  }
  function startRadioJob(kind, port) {
    if (!port) { toast('Choose a serial port.', 'warn'); return; }
    S.modalJobRunning = true; S.modalJobKind = kind;
    const start = $('#job-start'); if (start) { start.disabled = true; start.innerHTML = 'Starting…'; }
    const a = $('#job-area'); if (a) a.innerHTML = jobAreaHtml({ status: 'running', message: 'Opening the serial port…', done: 0, total: 0 });
    api(kind === 'read' ? '/api/radio/read' : '/api/radio/write', { port }).then((job) => {
      updateJobArea(job); pollModalJob();
    }).catch((e) => {
      S.modalJobRunning = false; toast(e.message, 'error');
      if (start) { start.disabled = false; start.innerHTML = kind === 'read' ? `${icon('refresh')} Try reading again` : `${icon('cable')} Start writing`; }
    });
  }
  function openReadModal() {
    const lastPort = S.radio.last_port || (S.radio.ports || [])[0]?.device || '/dev/ttyUSB0';
    const body = `<div class="modal-body">
      <div class="warn-banner">${icon('alert')}<div><b>This replaces the codeplug in the tool</b> with what is on the radio. ${S.cp.dirty ? 'You have unsaved changes here; save a copy first if you need them.' : 'The current codeplug is already saved in backups/ (or was just opened from a file).'}</div></div>
      <div class="help-content"><ol style="margin:0 0 12px;padding-left:19px"><li>Connect the programming cable to the radio and this computer.</li><li>Turn the radio on and leave it on a channel — not in a menu.</li><li>Choose the serial port below and press <b>Start reading</b>.</li></ol></div>
      <div class="field"><label for="read-port">Serial port</label><select id="read-port">${portOptions(lastPort)}</select><div class="hint">If no port is listed, connect the cable and reload this page. On Linux, your user normally needs to be in the <code>dialout</code> group. A read takes about 20 seconds for a codeplug this size.</div></div>
      <div id="job-area"></div>
    </div><div class="modal-foot" id="job-foot"><div class="left">The memory is checked with the radio's checksum. A backup is saved in <code>backups/</code>.</div>${cancelBtn}<button type="button" class="btn primary" id="job-start">${icon('upload')} Start reading</button></div>`;
    openModal(modalShell({ title: 'Read from radio', sub: 'Pull the whole codeplug off the radio into this tool.', ico: 'upload', body, size: '' }));
    $('#job-start').addEventListener('click', () => startRadioJob('read', $('#read-port').value));
  }
  function openWriteModal() {
    const cp = S.cp; const all = totalChannels(); const lastPort = S.radio.last_port || (S.radio.ports || [])[0]?.device || '/dev/ttyUSB0';
    const pages = cp.meta.pages || 0;
    const body = `<div class="modal-body">
      <div class="warn-banner red">${icon('alert')}<div><b>Writing replaces the radio's whole memory:</b> channels, zones, contacts, RX groups, scan lists and settings. A safety copy of the image being sent is saved in <code>backups/before-write-…</code>. Keep your own <b>.bin</b> backup too.</div></div>
      <div class="info-grid" style="grid-template-columns:130px 1fr;margin-bottom:12px"><div class="k">Codeplug</div><div class="v">${esc(cp.source || 'New codeplug')}</div><div class="k">Contents</div><div class="v">${all} channels · ${cp.zones.length} zones · ${cp.contacts.length} contacts · ${cp.rx_groups.length} RX groups · ${cp.scan_lists.length} scan lists</div><div class="k">Memory size</div><div class="v">${pages} pages (${fmt(pages * 2048)} bytes) · limit 255 pages</div></div>
      <div class="help-content small" style="margin-bottom:10px"><p><b>Blank channels:</b> the radio stores channels packed in their zones. Removed channels leave no gaps and are not written, so old channels are cleared from the radio.</p></div>
      <div class="field"><label for="write-port">Serial port</label><select id="write-port">${portOptions(lastPort)}</select></div>
      <label class="check" style="margin-top:13px;align-items:flex-start"><input type="checkbox" id="write-ack"><span>I saved a backup I can go back to, and I understand that writing replaces everything on the radio. I will keep the cable connected and the radio on until the transfer ends.</span></label>
      <div id="job-area"></div>
    </div><div class="modal-foot" id="job-foot"><div class="left">After writing, the radio restarts by itself. Wait about 30 seconds before reading it again.</div>${cancelBtn}<button type="button" class="btn primary" id="job-start" disabled>${icon('cable')} Start writing</button></div>`;
    openModal(modalShell({ title: 'Write to radio', sub: 'Send this whole codeplug to the radio and replace its memory.', ico: 'cable', body, size: '' }));
    $('#write-ack').addEventListener('change', () => { $('#job-start').disabled = !$('#write-ack').checked; });
    $('#job-start').addEventListener('click', () => startRadioJob('write', $('#write-port').value));
  }

  // -------------------------------------------------------------------------
  // Event delegation
  // -------------------------------------------------------------------------
  const ACTIONS = {
    'modal-close': () => closeModal(),
    'modal-backdrop': (el, e) => { if (e.target === el) closeModal(); },
    'open-help': (el) => openHelp(el.dataset.help),
    'open-setting-help': (el) => { const d = S.settingById[el.dataset.id]; if (d) openHelpText(d.label, d.help + (d.certain === false ? ' Note: the meaning of this field is less certain; check how the radio behaves after writing.' : '')); },
    'goto': (el) => { location.hash = '#' + el.dataset.view; },
    'goto-zone-channels': (el) => { S.zoneUid = el.dataset.zone; S.selectedChannels.clear(); location.hash = '#channels'; render(); },
    'read-open': openReadModal, 'write-open': openWriteModal, 'save-open': openSaveModal, 'open-open': openOpenModal, 'new-open': openNewModal,
    'identity-save': (el) => withButton(el, async () => { const res = await api('/api/identity', { radio_name: $('#id-radio-name').value.trim(), dmr_id: Number($('#id-dmr-id').value.trim() || 0) }); toast(res.message); await refresh(); }),
    'zone-select': (el) => { if (S.zoneUid === el.dataset.zone) return; S.zoneUid = el.dataset.zone; S.selectedChannels.clear(); render(); },
    'zone-add': () => openZoneModal(null),
    'zone-rename': (el) => openZoneModal(el.dataset.uid),
    'zone-delete': (el) => {
      const z = S.cp.zones.find((x) => x.uid === el.dataset.uid); if (!z) return;
      confirmModal({ title: `Delete zone “${z.name}”?`, html: `<p>This deletes the zone and its <b>${z.channels.length} channel${z.channels.length === 1 ? '' : 's'}</b>. Scan lists that used those channels are updated automatically.</p><p class="small muted">This changes the codeplug in the tool only. The radio is not changed until you write.</p>`, confirmLabel: 'Delete zone and channels', onConfirm: async () => {
        const res = await tryPost('/api/zones/delete', { uid: z.uid }); if (!res) return false; toast(res.message); S.zoneUid = null; S.selectedChannels.clear(); await refresh(); return true;
      } });
    },
    'zone-move': async (el) => { const res = await tryPost('/api/zones/move', { uid: el.dataset.uid, direction: el.dataset.dir }); if (res) { toast(res.message); await refresh(); } },
    'ch-toggle': (el) => { const u = el.dataset.uid; if (!u) return; if (S.selectedChannels.has(u)) S.selectedChannels.delete(u); else S.selectedChannels.add(u); updateChannelSelectionUI(); },
    'ch-select-all': (el) => { const zone = currentZone(); if (el.checked) S.selectedChannels = new Set(zone.channels.map((c) => c.uid)); else S.selectedChannels.clear(); updateChannelSelectionUI(); },
    'ch-edit': (el) => openChannelEditor(el.dataset.uid),
    'ch-edit-selected': () => { if (S.selectedChannels.size === 1) openChannelEditor([...S.selectedChannels][0]); },
    'ch-add': (el) => withButton(el, async () => { const res = await api('/api/channels/add', { zone_uid: currentZone().uid }); S.selectedChannels = new Set([res.uid]); await refresh(); openChannelEditor(res.uid); }),
    'ch-delete': () => {
      const n = S.selectedChannels.size; if (!n) return;
      confirmModal({ title: `Delete ${n} selected channel${n === 1 ? '' : 's'}?`, html: `<p>The channel${n === 1 ? '' : 's'} will be removed from <b>${esc(currentZone().name)}</b> and from scan lists. ${helpDot('blank_channels')}</p><p class="small muted">A zone always keeps at least one channel. This affects the tool's codeplug until you write or save.</p>`, confirmLabel: `Delete ${n} channel${n === 1 ? '' : 's'}`, onConfirm: async () => {
        const res = await tryPost('/api/channels/delete', { uids: [...S.selectedChannels] }); if (!res) return false; toast(res.message); S.selectedChannels.clear(); await refresh(); return true;
      } });
    },
    'ch-move': async (el) => { const res = await tryPost('/api/channels/move', { uids: [...S.selectedChannels], direction: el.dataset.dir }); if (res) { toast(res.message); await refresh(); } },
    'ch-copy': () => {
      const zone = currentZone(); const picked = zone.channels.filter((c) => S.selectedChannels.has(c.uid)); if (!picked.length) return;
      S.clipboard = picked.map((c) => JSON.parse(JSON.stringify(c))); updateChannelSelectionUI(); toast(`Copied ${picked.length} channel${picked.length === 1 ? '' : 's'}. Pick a zone and press Paste.`);
    },
    'ch-paste': (el) => withButton(el, async () => { if (!S.clipboard.length) return; const res = await api('/api/channels/paste', { channels: S.clipboard, zone_uid: currentZone().uid }); toast(res.message); await refresh(); }),
    'ch-move-zone': async () => { const target = $('#ch-move-target').value; if (!target) { toast('Choose a destination zone under “Move to zone…”.', 'warn'); return; } const res = await tryPost('/api/channels/move_zone', { uids: [...S.selectedChannels], target_zone_uid: target }); if (res) { toast(res.message); S.selectedChannels.clear(); await refresh(); } },
    'ch-export': () => download('/api/export/channels.csv'),
    'ch-import': () => openCsvImport('channels'),
    'shortcut-add': (el) => openShortcutModal(el.dataset.block),
    'dmr-tab': (el) => { S.contactTab = el.dataset.tab; render(); },
    'dmr-open-settings': () => { S.settingsTab = 'dmr'; location.hash = '#settings'; render(); },
    'contact-toggle': (el) => { const u = el.dataset.uid; if (!u) return; if (S.selectedContacts.has(u)) S.selectedContacts.delete(u); else S.selectedContacts.add(u); updateContactSelectionUI(); },
    'contact-select-all': (el) => { const shown = S.cp.contacts.filter((c) => !$(`#contact-table tr[data-contact-uid="${c.uid}"]`)?.style.display || $(`#contact-table tr[data-contact-uid="${c.uid}"]`).style.display !== 'none'); if (el.checked) shown.forEach((c) => S.selectedContacts.add(c.uid)); else S.selectedContacts.clear(); updateContactSelectionUI(); },
    'contact-add': (el) => withButton(el, async () => { const res = await api('/api/contacts/add', {}); await refresh(); openContactEditor(res.uid); }),
    'contact-edit': (el) => openContactEditor(el.dataset.uid),
    'contact-edit-selected': () => { if (S.selectedContacts.size === 1) openContactEditor([...S.selectedContacts][0]); },
    'contact-delete': () => {
      const n = S.selectedContacts.size; if (!n) return;
      confirmModal({ title: `Delete ${n} selected contact${n === 1 ? '' : 's'}?`, html: `<p>They are removed from RX groups too. Channels that called them are left with <b>no contact</b>; review those channels before writing. ${helpDot('contacts')}</p>`, confirmLabel: `Delete ${n} contact${n === 1 ? '' : 's'}`, onConfirm: async () => {
        const res = await tryPost('/api/contacts/delete', { uids: [...S.selectedContacts] }); if (!res) return false; toast(res.message); S.selectedContacts.clear(); await refresh(); return true;
      } });
    },
    'contacts-export': () => download('/api/export/contacts.csv'),
    'contacts-import': () => openCsvImport('contacts'),
    'list-add': (el) => openListEditor(el.dataset.kind, null),
    'list-edit': (el) => openListEditor(el.dataset.kind, el.dataset.uid),
    'list-delete': (el) => {
      const kind = el.dataset.kind; const item = S.cp[kind].find((x) => x.uid === el.dataset.uid); if (!item) return;
      confirmModal({ title: `Delete “${item.name}”?`, html: `<p>Channels that use this ${kind === 'rx_groups' ? 'RX group' : 'scan list'} are left with none. The members themselves are not deleted.</p>`, confirmLabel: 'Delete list', onConfirm: async () => {
        const res = await tryPost('/api/lists/delete', { kind, uids: [item.uid] }); if (!res) return false; toast(res.message); await refresh(); return true;
      } });
    },
    'list-move': async (el) => { const res = await tryPost('/api/lists/move', { kind: el.dataset.kind, uid: el.dataset.uid, direction: el.dataset.dir }); if (res) { toast(res.message); await refresh(); } },
    'rep-search': () => doRepeaterSearch(),
    'rep-toggle': (el) => { const id = String(el.dataset.uid ?? el.dataset.repId ?? ''); const key = S.repResult?.results.find((r) => String(r.id) === id)?.id; if (key == null) return; if (S.repSelected.has(key)) S.repSelected.delete(key); else S.repSelected.add(key); updateRepeaterSelectionUI(); },
    'rep-select-all': (el) => { if (!S.repResult) return; if (el.checked) S.repSelected = new Set(S.repResult.results.filter((r) => r.can_add).map((r) => r.id)); else S.repSelected.clear(); updateRepeaterSelectionUI(); },
    'rep-add': () => doRepeaterAdd(),
    'settings-tab': (el) => { S.settingsTab = el.dataset.tab; render(); if (S.settingsTab === 'updates' && (!S.update || S.update.status === 'idle')) checkForUpdates(); },
    'settings-discard': () => { S.settingsDraft = {}; render(); },
    'settings-save': () => saveSettingsDraft(),
    'update-check': () => checkForUpdates(),
    'update-install': () => installUpdate(),
  };

  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-action]'); if (!el) return;
    const action = el.dataset.action; if (action === '') return;
    const fn = ACTIONS[action]; if (!fn) return;
    if (el.tagName === 'A') e.preventDefault();
    try { const r = fn(el, e); if (r && typeof r.then === 'function') r.catch((err) => toast(err.message || String(err), 'error')); } catch (err) { toast(err.message || String(err), 'error'); }
  });
  document.addEventListener('change', (e) => {
    const el = e.target;
    if (el.dataset && el.dataset.setting) { onSettingChange(el); return; }
    if (el.id === 'rep-target') { S.repTarget = el.value; return; }
    if (el.id === 'contact-search') return;
  });
  document.addEventListener('input', (e) => {
    const el = e.target;
    if (el.id === 'contact-search') {
      S.contactQuery = el.value;
      const q = S.contactQuery.trim().toLowerCase();
      $$('#contact-table tbody tr[data-contact-uid]').forEach((tr) => { tr.style.display = !q || (tr.dataset.search || '').includes(q) ? '' : 'none'; });
    }
  });
  document.addEventListener('dblclick', (e) => {
    const chRow = e.target.closest('#channel-table tbody tr[data-uid]');
    if (chRow) { openChannelEditor(chRow.dataset.uid); return; }
    const ctRow = e.target.closest('#contact-table tbody tr[data-contact-uid]');
    if (ctRow) { openContactEditor(ctRow.dataset.contactUid); return; }
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('#modal-root').innerHTML.trim()) closeModal(); });
  window.addEventListener('hashchange', () => { if (!S.cp) return; if (currentView() !== 'channels') S.selectedChannels.clear(); window.scrollTo(0, 0); render(); });

  async function boot() {
    // Keep the opening splash on screen for at least 4 seconds while the app loads.
    const minSplash = new Promise((resolve) => setTimeout(resolve, Math.max(0, 4000 - performance.now())));
    let loadError = null;
    try { await Promise.all([refresh({ deferRender: true }), minSplash]); }
    catch (e) { loadError = e; await minSplash; }
    if (loadError) {
      $('#app').innerHTML = `<div class="boot-screen"><div class="boot-mark">!</div><div class="boot-text" style="max-width:420px;text-align:center;line-height:1.6"><b>OpenCPS could not load.</b><br>${esc(loadError.message)}<br><br>Start the server with <code>python3 app.py</code> and reload this page.</div></div>`;
      return;
    }
    render();
    try {
      const st = await apiGet('/api/update/status');
      if (st && ['downloading', 'installing', 'restarting'].includes(st.status)) {
        S.update = st;
        if (st.status === 'restarting') { S.updateTarget = st.latest_version || st.installed_version || ''; waitForRestart(S.updateTarget); }
        else pollUpdateStatus();
        rerenderUpdates();
      }
    } catch (e) { /* no update job to resume */ }
  }
  boot();
})();
