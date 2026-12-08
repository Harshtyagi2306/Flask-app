const form = document.querySelector('#task-form');
const input = document.querySelector('#task-title');
const list = document.querySelector('#task-list');
const errorBox = document.querySelector('#error');
const empty = document.querySelector('#empty');

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || `Request failed (${response.status})`);
  return body;
}

function render(tasks) {
  list.replaceChildren();
  empty.hidden = tasks.length !== 0;
  for (const task of tasks) {
    const item = document.createElement('li');
    item.className = task.completed ? 'completed' : '';
    const title = document.createElement('span');
    title.textContent = task.title;
    const button = document.createElement('button');
    button.textContent = task.completed ? 'Completed' : 'Mark complete';
    button.disabled = task.completed;
    button.addEventListener('click', async () => {
      showError('');
      button.disabled = true;
      try {
        await apiRequest(`/api/tasks/${task.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ completed: true }),
        });
        await loadTasks();
      } catch (error) {
        showError(error.message);
        button.disabled = false;
      }
    });
    item.append(title, button);
    list.append(item);
  }
}

async function loadTasks() {
  try {
    render(await apiRequest('/api/tasks'));
  } catch (error) {
    showError(error.message);
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showError('');
  const button = form.querySelector('button');
  button.disabled = true;
  try {
    await apiRequest('/api/tasks', {
      method: 'POST',
      body: JSON.stringify({ title: input.value }),
    });
    input.value = '';
    await loadTasks();
  } catch (error) {
    showError(error.message);
  } finally {
    button.disabled = false;
  }
});

loadTasks();

