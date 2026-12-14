const token = sessionStorage.getItem('bp_token');
const message = document.getElementById('message');
const packagesEl = document.getElementById('packages');
const statusText = {MENUNGGU_DIPROSES:'Menunggu diproses', SEDANG_DISIAPKAN:'Sedang disiapkan', SIAP_DIAMBIL:'Siap diambil', SUDAH_DITERIMA:'Sudah diterima'};
const STEPS = ['MENUNGGU_DIPROSES','SEDANG_DISIAPKAN','SIAP_DIAMBIL','SUDAH_DITERIMA'];
function journeyHTML(status){
  const idx = Math.max(0, STEPS.indexOf(status));
  const dots = [0,1,2,3].map(i => `<span class="j-dot${i<=idx?' on':''}${i===idx?' now':''}"></span>`);
  const segs = [0,1,2].map(i => `<span class="j-seg${i<idx?' on':''}"><i></i></span>`);
  return `<div class="journey" role="img" aria-label="Progres paket: ${statusText[status]||status}">${dots[0]}${segs[0]}${dots[1]}${segs[1]}${dots[2]}${segs[2]}${dots[3]}</div>`;
}
const CHECK_SVG = '<svg class="j-check" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5 6.5 12 13 4.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function esc(value){return String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));}
async function api(path, options={}) {
  const response = await fetch(path, {...options, headers:{...(options.headers||{}), Authorization:`Bearer ${token}`}});
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Permintaan gagal.');
  return data;
}
if (!token) window.location.href='/';
const msgEl = document.getElementById('message');
let msgTimer;
function notify(text){
  clearTimeout(msgTimer);
  msgEl.classList.remove('fading');
  msgEl.textContent = text;
  // Pesan otomatis memudar setelah 3,5 detik agar tampilan tetap bersih.
  msgTimer = setTimeout(()=>{ msgEl.classList.add('fading'); setTimeout(()=>{ msgEl.textContent=''; msgEl.classList.remove('fading'); },400); },3500);
}
async function loadProfile(){
  const data = await api('/auth/me');
  if(data.user.role !== 'PENERIMA') { sessionStorage.removeItem('bp_token'); window.location.href='/'; return; }
  document.getElementById('welcome-text').textContent = `Halo, ${data.user.username}. Berikut informasi paket yang dialokasikan untuk akun Anda.`;
  if(data.user.harus_ganti_password) {
    document.getElementById('password-alert').classList.remove('hidden');
    packagesEl.innerHTML = '<p class="muted">Silakan ganti password awal terlebih dahulu untuk melihat paket.</p>';
    return false;
  }
  return true;
}
async function loadPackages(){
  packagesEl.innerHTML = Array(3).fill('<div class="skel-card"><span class="sk sk-a"></span><span class="sk sk-b"></span><span class="sk sk-c"></span></div>').join('');
  try {
    const rows = await api('/recipient/me/packages');
    if(!rows.length){
      packagesEl.innerHTML = `<div class="empty-state"><svg class="parked-truck" viewBox="0 0 150 74" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><rect x="4" y="16" width="78" height="38" rx="4" fill="#244F3E"/><rect x="8" y="47" width="70" height="3" rx="1.5" fill="#D17A4C"/><path d="M84 54 V26 q0-4 4-4 h16 q5 0 8 4 l10 13 q2 2.5 2 5.5 v9 z" fill="#2F7651"/><path d="M92 27 h10 q3.5 0 5.5 3 l6 8 h-21.5 z" fill="#F3F6F0" opacity="0.92"/><circle cx="30" cy="60" r="10" fill="#20372E"/><circle cx="30" cy="60" r="4.5" fill="#F3F6F0"/><circle cx="112" cy="60" r="10" fill="#20372E"/><circle cx="112" cy="60" r="4.5" fill="#F3F6F0"/></svg><h3>Belum ada paket bantuan</h3><p>Belum ada paket yang dialokasikan untuk akun Anda. Silakan hubungi petugas bantuan jika memerlukan informasi.</p></div>`;
      return;
    }
    packagesEl.innerHTML = rows.map(p=>{
      const done = p.status==='SUDAH_DITERIMA';
      const check = done ? CHECK_SVG : '';
      return `<article class="package-card"><h3>${esc(p.kode_paket)}</h3>${journeyHTML(p.status)}<span class="status ${p.status==='SIAP_DIAMBIL'?'ready':done?'done':''}">${check}${esc(statusText[p.status]||p.status)}</span><p>Total berat: ${Number(p.total_berat).toFixed(2)} kg</p><p>Dibuat: ${esc(p.created_at)}</p><button class="primary-btn" data-id="${p.id}">Lihat detail</button></article>`;
    }).join('');
    packagesEl.querySelectorAll('button[data-id]').forEach(btn=>btn.addEventListener('click',()=>loadDetail(btn.dataset.id)));
  } catch(error){packagesEl.innerHTML=`<p class="message">${esc(error.message)}</p>`;}
}
async function loadDetail(id){
  try {
    const data = await api(`/recipient/me/packages/${id}`); const p=data.package;
    document.getElementById('detail-section').classList.remove('hidden');
    document.getElementById('detail-content').innerHTML = journeyHTML(p.status) + `<div class="detail-meta"><div><strong>Kode paket</strong><br>${esc(p.kode_paket)}</div><div><strong>Status</strong><br>${esc(statusText[p.status]||p.status)}</div><div><strong>Lokasi pengambilan</strong><br>${esc(p.lokasi_ambil||'Belum tersedia')}</div><div><strong>Waktu pengambilan</strong><br>${esc(p.waktu_ambil||'Belum tersedia')}</div></div><h3>Ringkasan isi bantuan</h3><table><thead><tr><th>Barang</th><th>Jumlah</th></tr></thead><tbody>${data.items.map(i=>`<tr><td>${esc(i.nama)}</td><td>${i.jumlah} ${esc(i.satuan)}</td></tr>`).join('') || '<tr><td colspan="2">Isi paket belum tersedia.</td></tr>'}</tbody></table>`;
    document.getElementById('detail-section').scrollIntoView({behavior:'smooth'});
  } catch(error){notify(error.message);}
}
document.getElementById('refresh').addEventListener('click',loadPackages);
document.getElementById('close-detail').addEventListener('click',()=>document.getElementById('detail-section').classList.add('hidden'));
document.getElementById('logout').addEventListener('click',()=>{sessionStorage.removeItem('bp_token');window.location.href='/';});
document.getElementById('change-password-form').addEventListener('submit',async event=>{
  event.preventDefault(); msgEl.textContent=''; msgEl.classList.remove('fading');
  const pwdBtn = event.target.querySelector('button[type="submit"], .primary-btn');
  pwdBtn.classList.add('is-loading'); pwdBtn.disabled = true;
  try{
    await api('/auth/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password_lama:document.getElementById('old-password').value,password_baru:document.getElementById('new-password').value})});
    sessionStorage.removeItem('bp_token'); alert('Password berhasil diganti. Silakan login kembali.'); window.location.href='/';
  }catch(error){
    notify(error.message);
    pwdBtn.classList.remove('is-loading'); pwdBtn.disabled = false;
  }
});
(async()=>{try{const canView=await loadProfile();if(canView) await loadPackages();}catch(error){sessionStorage.removeItem('bp_token');window.location.href='/';}})();
