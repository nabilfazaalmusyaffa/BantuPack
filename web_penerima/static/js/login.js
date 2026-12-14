const form = document.getElementById('login-form');
const message = document.getElementById('message');
const loginBtn = form.querySelector('.primary-btn');
let msgTimer;
function notify(text) {
  clearTimeout(msgTimer);
  message.classList.remove('fading');
  message.textContent = text;
  // Pesan otomatis memudar setelah 3,5 detik agar tampilan tetap bersih.
  msgTimer = setTimeout(() => {
    message.classList.add('fading');
    setTimeout(() => { message.textContent = ''; message.classList.remove('fading'); }, 400);
  }, 3500);
}
form.addEventListener('submit', async (event) => {
  event.preventDefault(); message.textContent = '';
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;
  loginBtn.classList.add('is-loading'); loginBtn.disabled = true;
  try {
    const response = await fetch('/auth/login', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({username, password})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Login gagal.');
    if (data.user.role !== 'PENERIMA') throw new Error('Portal ini khusus akun Penerima Bantuan.');
    sessionStorage.setItem('bp_token', data.access_token);
    window.location.href = '/dashboard';
  } catch (error) {
    notify(error.message);
    loginBtn.classList.remove('is-loading'); loginBtn.disabled = false;
  }
});
