// Signs in and hands the session token to the farmer app, which reads sessionStorage['fyp-token'].
document.getElementById('login').addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = document.getElementById('message');
  message.textContent = '';
  try {
    const response = await fetch('../api/v1/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user: document.getElementById('user').value,
        password: document.getElementById('password').value,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      message.textContent = data.error?.message ?? 'Sign-in failed';
      return;
    }
    sessionStorage.setItem('fyp-token', data.token);
    location.assign('../');
  } catch {
    message.textContent = 'No answer from the server';
  }
});
