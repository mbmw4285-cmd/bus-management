let studentMap,driverMap,driverMarker,driverWatch=null,driverInterval=null;
function initStudentMap(lat,lon){
 const el=document.getElementById('map'); if(!el)return;
 studentMap=L.map('map').setView([lat,lon],12);
 L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(studentMap);
 fetch('/api/buses').then(r=>r.json()).then(buses=>buses.forEach(b=>{if(b.latitude&&b.longitude)L.marker([b.latitude,b.longitude]).addTo(studentMap).bindPopup(`${b.bus_number} · ${b.route_name||'Route not set'}`)}));
}
function refreshBuses(){
 const box=document.getElementById('bus-list');if(!box)return;
 fetch('/api/buses').then(r=>r.json()).then(buses=>{
  box.innerHTML=buses.length?buses.map(b=>`<div class="bus-card"><div class="bus-avatar">🚌</div><div><b>${escapeHtml(b.bus_number)}</b><small>${escapeHtml(b.route_name||'No route')} · ${escapeHtml(b.driver_name||'Driver not set')}</small></div><span class="gps ${b.latitude!==null?'on':''}">${b.latitude!==null?'GPS live':'No GPS'}</span></div>`).join(''):'<p class="muted">No buses configured.</p>';
 });
}
function findNearest(){
 const out=document.getElementById('nearest-results');out.textContent='Getting your location…';
 if(!navigator.geolocation){out.textContent='Geolocation is not supported by this browser.';return}
 navigator.geolocation.getCurrentPosition(pos=>{
  const {latitude:lat,longitude:lon}=pos.coords;
  fetch(`/api/nearest?lat=${lat}&lon=${lon}`).then(r=>r.json()).then(rows=>{
   out.innerHTML=rows.length?rows.map((s,i)=>`<div class="nearest-row"><b>${i+1}. ${escapeHtml(s.stop_name)}</b><span>${s.distance_km} km</span><small>${escapeHtml(s.route_name)} · ${escapeHtml(s.arrival_time||'Time not set')} · ${escapeHtml(s.bus_number||'Bus not assigned')}</small></div>`).join(''):'No stops have been added yet.';
   if(studentMap){studentMap.setView([lat,lon],14);L.marker([lat,lon]).addTo(studentMap).bindPopup('Your current location').openPopup();if(rows[0])L.marker([rows[0].latitude,rows[0].longitude]).addTo(studentMap).bindPopup('Nearest stop: '+rows[0].stop_name)}
  });
 },()=>out.textContent='Location permission denied. Please enable location access in your browser.',{enableHighAccuracy:true,timeout:12000});
}
function initDriverMap(){const el=document.getElementById('driver-map');if(!el)return;driverMap=L.map('driver-map').setView([17.4399,78.4983],12);L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(driverMap)}
function startDriverTracking(){
 if(!navigator.geolocation){setGps('This browser does not support GPS.');return}
 if(driverWatch!==null)return;
 setGps('Waiting for GPS permission…');
 driverWatch=navigator.geolocation.watchPosition(pos=>{
  const lat=pos.coords.latitude,lon=pos.coords.longitude,bus_id=document.getElementById('driver-bus').value;
  fetch('/api/location',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({bus_id,latitude:lat,longitude:lon})})
   .then(r=>r.json()).then(data=>{setGps(data.success?`Sharing location · ${lat.toFixed(5)}, ${lon.toFixed(5)}`:'Could not update bus location.')});
  if(driverMarker)driverMarker.setLatLng([lat,lon]);else driverMarker=L.marker([lat,lon]).addTo(driverMap);
  driverMap.setView([lat,lon],15);
 },err=>setGps('GPS error: '+err.message),{enableHighAccuracy:true,maximumAge:5000,timeout:15000});
}
function stopDriverTracking(){if(driverWatch!==null){navigator.geolocation.clearWatch(driverWatch);driverWatch=null}setGps('GPS sharing stopped.')}
function setGps(msg){const el=document.getElementById('gps-status');if(el)el.textContent=msg}
function escapeHtml(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
