self.addEventListener("push", (event) => {
  let data = { title: "Muscu Tracker", body: "C’est l’heure de ta séance !" };
  if (event.data) {
    try {
      data = event.data.json();
    } catch {
      data = { title: "Muscu Tracker", body: event.data.text() };
    }
  }
  event.waitUntil(
    self.registration.showNotification(data.title, {
      body: data.body,
      icon: "/favicon.svg",
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow("/"));
});
