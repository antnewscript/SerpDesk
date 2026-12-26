self.addEventListener("fetch",function(e){if(e.request.method!=="GET"||new URL(e.request.url).origin!==location.origin)return;
e.respondWith(fetch(e.request).then(function(r){if(r.ok){var c=r.clone();caches.open("serpdesk").then(function(k){k.put(e.request,c)})}return r}).catch(function(){return caches.match(e.request)}))});
