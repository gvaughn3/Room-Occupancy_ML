// ---- Map setup ----
const imageWidth = 2746;
const imageHeight = 2583;

const normalStyle = { color: "#005035", weight: 2, opacity: 0.6, fillColor: "#005035", fillOpacity: 0.18 };
const hoverStyle = { color: "#005035", weight: 3, opacity: 1, fillColor: "#a49665", fillOpacity: 0.45 };

const map = L.map("map", { crs: L.CRS.Simple, minZoom: -2, zoomSnap: 0.1 });
const bounds = [[0, 0], [imageHeight, imageWidth]];

const panel = document.getElementById("panel");
const panelName = document.getElementById("panel-name");
const panelClose = document.getElementById("panel-close");
const panelFloors = document.getElementById("panel-floors");

L.imageOverlay("campus-map.png", bounds).addTo(map);
map.fitBounds(bounds);
// Zoom in so the map image fills the whole box (no empty bands)
map.setView(map.getCenter(), map.getBoundsZoom(bounds, true));

// ---- Building data ----
const buildings = [
  {
    id: "04",
    name: "Atkins Library",
    floors: [
      { id: "G", label: "Ground Floor" },
      { id: "1", label: "Floor 1" },
      { id: "2", label: "Floor 2" },
      { id: "3", label: "Floor 3" },
      { id: "4", label: "Floor 4" },
      { id: "5", label: "Floor 5" },
      { id: "6", label: "Floor 6" },
      { id: "7", label: "Floor 7" },
      { id: "8", label: "Floor 8" },
      { id: "9", label: "Floor 9" },
      { id: "10", label: "Floor 10" }
    ],
    corners: [[1205, 1528], [1400, 1524], [1390, 1774], [1300, 1772], [1296, 1914], [1194, 1912]]
  },

  {
    id: "46",
    name: "Student Activity Center",
    floors: [
      { id: "1", label: "Arena/Food Court"},
      { id: "2", label: "Gym"}
    ],
    corners: [
      [1288, 990],
      [1566, 997],
      [1567, 1054],
      [1656, 1057],
      [1651, 1256],
      [1563, 1255],
      [1561, 1275],
      [1281, 1268]
    ]
  },

  {
    id: "17",
    name: "Belk Gym",
    floors: [
      { id: "G", label: "Ground Floor"},
      { id: "2", label: "Floor 2"}
    ],
    corners: [
      [1046, 768],
      [1121, 770],
      [1122, 674],
      [1217, 674],
      [1216, 770],
      [1289, 773],
      [1284, 926],
      [1043, 920]
    ]
  },

  {
    id: "96",
    name: "REC Center",
    floors: [
      { id: "1", label: "Floor 1"},
      { id: "2", label: "Floor 2"},
      { id: "G", label: "Ground Floor"},
      { id: "4", label: "Floor 4"},
      { id: "5", label: "Floor 5"}
    ],
    corners: [
      [2125, 772],
      [2126, 1005],
      [2113, 1030],
      [2100, 1117],
      [2069, 1150],
      [2022, 1144],
      [1998, 1090],
      [2020, 1016],
      [2012, 1004],
      [2016, 773]
    ]
  },

  {
    id: "69",
    name: "Student Union",
    floors: [
      { id: "LL", label: "Lower Level"},
      { id: "1", label: "Floor 1"},
      { id: "M", label: "Mezzanine Level"},
      { id: "2", label: "Floor 2"},
      { id: "3", label: "Floor 3"}
    ],
    corners: [
      [2217, 1187],
      [2277, 1258],
      [2274, 1406],
      [2206, 1407],
      [2124, 1491],
      [2044, 1407],
      [2076, 1376],
      [2080, 1278],
      [2045, 1246],
      [2128, 1164],
      [2173, 1221]
    ]
  },

  {
    id: "05",
    name: "Cone center",
    floors: [
      { id: "G", label: "Ground Floor"},
      { id: "2", label: "Floor 2"},
      { id: "3", label: "Floor 3"}
    ],
    corners: [
    [1226, 1368],
    [1225, 1536],
    [1083, 1531],
    [1081, 1441],
    [995, 1439],
    [989, 1509],
    [923, 1513],
    [933, 1349],
    [1064, 1352],
    [1064, 1414],
    [1082, 1415],
    [1088, 1368]
    ]
  },

  {
    id: "34",
    name: "Prospector",
    floors: [
      { id: "G", label: "Ground Floor"},
      { id: "2", label: "Floor 2"}
    ],
    corners: [
    [1705, 1982],
    [1700, 2085],
    [1482, 2086],
    [1487, 1968]
    ]
  },

  {
    id: "82",
    name: "South Village Crossing",
    floors: [
      { id: "G", label: "Ground Floor"},
      { id: "2", label: "Floor 2"}
    ],
    corners: [
    [416, 923],
    [473, 1035],
    [367, 1105],
    [342, 1064],
    [291, 1095],
    [256, 1041],
    [269, 976],
    [328, 937],
    [348, 970]
    ]
  },

  {
    id: "56",
    name: "Woodward Hall",
    floors: [
      { id: "G", label: "Ground Floor"},
      { id: "2", label: "Floor 2"},
      { id: "3", label: "Floor 3"},
      { id: "4", label: "Floor 4"}
    ],
    corners: [
    [1878, 774],
    [1868, 1083],
    [1780, 1073],
    [1779, 851],
    [1606, 857],
    [1610, 758]
    ]
  },

  {
      id: "52",
      name: "Mebane Hall",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"},
        { id: "4", label: "Floor 4"},
      ],
      corners: [
        [1940, 1151],
        [1940, 1291],
        [1742, 1289],
        [1749, 1149]
      ]
  },

  {
      id: "63",
      name: "CHHS",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"},
        { id: "4", label: "Floor 4"}
      ],
      corners: [
        [1942, 1356],
        [1946, 1472],
        [1743, 1478],
        [1726, 1525],
        [1618, 1527],
        [1621, 1345]
      ]
  },

  {
      id: "12",
      name: "Smith",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1708, 1822],
        [1706, 1978],
        [1580, 1970],
        [1579, 1928],
        [1497, 1931],
        [1502, 1802]
      ]
  },

  {
      id: "42",
      name: "Cameron Hall",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1940, 1856],
        [1939, 2075],
        [1779, 2077],
        [1783, 1855]
      ]
  },

  {
      id: "20",
      name: "McEniry",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"},
        { id: "4", label: "Floor 4"}
      ],
      corners: [
      [1780, 2108],
      [1772, 2317],
      [1585, 2315],
      [1586, 2199],
      [1668, 2196],
      [1664, 2110]
    ]
  },

  {
      id: "35",
      name: "Friday",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"}
      ],
      corners: [
        [1525, 2203],
        [1525, 2355],
        [1346, 2361],
        [1351, 2193]
      ]
  },

  {
      id: "45",
      name: "Fretwell",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"},
        { id: "4", label: "Floor 4"}
      ],
      corners: [
      [1490, 2408],
      [1425, 2539],
      [1370, 2657],
      [1288, 2661],
      [1290, 2402]
    ]
  },

  {
      id: "1",
      name: "Kennedy",
      floors: [
        { id: "G", label: "Ground Floor"}
      ],
      corners: [
        [1387, 1975],
        [1387, 2085],
        [1280, 2082],
        [1280, 1969]
      ]
  },

  {
      id: "48",
      name: "Cato Hall",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"}
      ],
      corners: [
      [1222, 2554],
      [1220, 2627],
      [1089, 2627],
      [1093, 2554]
    ]
  },

  {
      id: "41",
      name: "Storrs",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1034, 2373],
        [1016, 2585],
        [775, 2552],
        [779, 2373]
      ]
  },

  {
      id: "51",
      name: "Robinson Hall",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"}
      ],
      corners: [
        [772, 2192],
        [770, 2359],
        [512, 2363],
        [519, 2175]
      ]
  },

  {
      id: "19",
      name: "Rowe",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [955, 1974],
        [949, 2170],
        [762, 2167],
        [765, 1972]
      ]
  },

  {
      id: "36",
      name: "Reese",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [962, 1556],
        [957, 1667],
        [891, 1667],
        [895, 1555]
      ]
  },

  {
      id: "87",
      name: "Johnson Band Center",
      floors: [
        { id: "G", label: "Ground Floor"}
      ],
      corners: [
        [766, 2537],
        [765, 2602],
        [673, 2603],
        [674, 2532]
      ]
  },

  {
      id: "97",
      name: "Klein Hall",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"},
        { id: "3", label: "Floor 3"}
      ],
      corners: [
        [2147, 2161],
        [2148, 2217],
        [2246, 2215],
        [2243, 2280],
        [2154, 2278],
        [2150, 2381],
        [2073, 2384],
        [2069, 2165]
      ]
  },

  {
      id: "39",
      name: "Auxiliary Services Building",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1937, 2107],
        [1934, 2181],
        [1814, 2180],
        [1818, 2106]
      ]
  },

  {
      id: "2",
      name: "Macy",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1304, 2129],
        [1298, 2183],
        [1177, 2183],
        [1178, 2125]
      ]
  },

  {
      id: "16",
      name: "Barnard",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1302, 2185],
        [1300, 2306],
        [1212, 2305],
        [1214, 2262],
        [1248, 2261],
        [1250, 2185]
      ]
  },

  {
      id: "8",
      name: "Denny",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1211, 2254],
        [1209, 2356],
        [1082, 2356],
        [1085, 2252]
      ]
  },

  {
      id: "9",
      name: "Garinger",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1082, 2258],
        [1081, 2302],
        [997, 2301],
        [999, 2179],
        [1050, 2181],
        [1051, 2257]
      ]
  },

  {
      id: "10",
      name: "Winningham",
      floors: [
        { id: "G", label: "Ground Floor"},
        { id: "2", label: "Floor 2"}
      ],
      corners: [
        [1125, 2126],
        [1125, 2180],
        [996, 2178],
        [996, 2123]
      ]
  }

];

// ---- Draw one building and give it hover behavior ----
function busyColor(percent) {
  if (percent < 50) return "#2e8b57";   // green
  if (percent < 75) return "#d9a520";   // yellow
  return "#c8553d";                     // red
}

function buildingPercentNow(building) {
  let total = 0;
  for (const floor of building.floors) {
    total += getDayData(building, floor, todayIndex())[currentHour()];
  }
  return Math.round(total / building.floors.length);
}

function addBuilding(building) {
  const color = busyColor(buildingPercentNow(building));
  const style = { color: color, weight: 2, opacity: 0.9, fillColor: color, fillOpacity: 0.55 };
  const hover = { color: color, weight: 3, opacity: 1, fillColor: color, fillOpacity: 0.8 };
  const shape = L.polygon(building.corners, style).addTo(map);

  shape.on("mouseover", function () {
    shape.setStyle(hover);
  });

  shape.on("mouseout", function () {
    shape.setStyle(style);
  });

  shape.bindTooltip(building.name);

  shape.on("click", function () {
    openPanel(building);
  });
}

function openPanel(building) {
  panelName.textContent = building.name;
  selectedBuilding = building;
  selectedFloor = building.floors[0];
  selectedDay = todayIndex();
  selectedHour = currentHour();
  panel.hidden = false;
  map.invalidateSize();
  renderFloors(building);
}

function closePanel() {
  panel.hidden = true;
  map.invalidateSize();
}

panelClose.addEventListener("click", closePanel);

// ---- Fake occupancy data (TEMPORARY: replace with back end predictions) ----
const DAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
const DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const FIRST_HOUR = 8;   // 8 AM
const LAST_HOUR = 22;   // 10 PM

// Small seeded random generator so the fake numbers stay the same
// for a given building/floor/day instead of changing on every click.
function seededRandom(seedText) {
  let h = 1779033703 ^ seedText.length;
  for (let i = 0; i < seedText.length; i++) {
    h = Math.imul(h ^ seedText.charCodeAt(i), 3432918353);
    h = (h << 13) | (h >>> 19);
  }
  let a = h >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Returns { 8: 35, 9: 42, ... 22: 20 } for one floor on one day (0 = Monday)
function getDayData(building, floor, dayIndex) {
  const random = seededRandom(building.id + "-" + floor.id + "-" + dayIndex);
  const weekend = dayIndex >= 5;
  const peakHour = 12 + Math.floor(random() * 6);        // busiest around 12pm-5pm
  const peakHeight = (weekend ? 40 : 65) + random() * 35;
  const data = {};

  for (let hour = FIRST_HOUR; hour <= LAST_HOUR; hour++) {
    const distance = Math.abs(hour - peakHour);
    const curve = Math.exp(-(distance * distance) / 24);
    const noise = (random() - 0.5) * 20;
    const value = peakHeight * curve + 8 + noise;
    data[hour] = Math.max(2, Math.min(100, Math.round(value)));
  }
  return data;
}

function todayIndex() {
  return (new Date().getDay() + 6) % 7;   // JS has Sunday = 0, we want Monday = 0
}

function currentHour() {
  return Math.max(FIRST_HOUR, Math.min(LAST_HOUR, new Date().getHours()));
}

function formatHour(hour) {
  const suffix = hour >= 12 ? "PM" : "AM";
  const twelveHour = hour % 12 === 0 ? 12 : hour % 12;
  return twelveHour + " " + suffix;
}

function busyLabel(percent) {
  if (percent < 25) return "Not busy";
  if (percent < 50) return "A little busy";
  if (percent < 75) return "Busy";
  return "Very busy";
}

// ---- Side panel state ----
let selectedBuilding = null;
let selectedFloor = null;
let selectedDay = todayIndex();
let selectedHour = currentHour();

function renderFloors(building) {
  panelFloors.textContent = "";

  // Floor picker (shows the current occupancy for each floor)
  const floorList = document.createElement("div");
  floorList.className = "floor-list";

  for (const floor of building.floors) {
    const percent = getDayData(building, floor, todayIndex())[currentHour()];
    const button = document.createElement("button");
    button.type = "button";
    button.className = "floor-button" + (floor === selectedFloor ? " active" : "");
    const name = document.createElement("span");
    name.textContent = floor.label;
    const badge = document.createElement("span");
    badge.className = "badge " + (percent < 50 ? "low" : percent < 75 ? "mid" : "high");
    badge.textContent = percent + "%";
    button.append(name, badge);
    button.addEventListener("click", function () {
      selectedFloor = floor;
      renderFloors(building);
    });
    floorList.appendChild(button);
  }
  panelFloors.appendChild(floorList);

  panelFloors.appendChild(buildChart(building, selectedFloor));
}

function buildChart(building, floor) {
  const data = getDayData(building, floor, selectedDay);
  const isToday = selectedDay === todayIndex();
  const nowHour = currentHour();

  const wrapper = document.createElement("div");
  wrapper.className = "popular-times";

  const title = document.createElement("h3");
  title.textContent = "Popular times: " + floor.label;
  wrapper.appendChild(title);

  // Day tabs
  const tabs = document.createElement("div");
  tabs.className = "day-tabs";
  DAYS.forEach(function (dayLabel, index) {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.className = "day-tab" + (index === selectedDay ? " active" : "");
    tab.textContent = dayLabel;
    tab.addEventListener("click", function () {
      selectedDay = index;
      // Default to the current hour on today, noon on other days
      selectedHour = index === todayIndex() ? currentHour() : 12;
      renderFloors(building);
    });
    tabs.appendChild(tab);
  });
  wrapper.appendChild(tabs);

  // Message above the chart
  const message = document.createElement("div");
  message.className = "chart-message";
  const percent = data[selectedHour];
  const verb = isToday && selectedHour === nowHour ? "Currently" : "Predicted";
  message.innerHTML =
    "<strong>" + verb + " " + percent + "% occupancy at " + formatHour(selectedHour) + "</strong>" +
    "<span>" + busyLabel(percent) + " · " + DAY_NAMES[selectedDay] + "</span>";
  wrapper.appendChild(message);

  // Bars
  const chart = document.createElement("div");
  chart.className = "chart";

  for (let hour = FIRST_HOUR; hour <= LAST_HOUR; hour++) {
    const bar = document.createElement("button");
    bar.type = "button";
    bar.className = "bar";
    if (hour === selectedHour) bar.classList.add("selected");
    else if (isToday && hour === nowHour) bar.classList.add("now");
    bar.style.height = data[hour] + "%";
    bar.setAttribute("aria-label", data[hour] + "% at " + formatHour(hour));
    bar.addEventListener("click", function () {
      selectedHour = hour;
      renderFloors(building);
    });
    chart.appendChild(bar);
  }
  wrapper.appendChild(chart);

  // Hour labels every 3 hours
  const axis = document.createElement("div");
  axis.className = "chart-axis";
  for (let hour = FIRST_HOUR; hour <= LAST_HOUR; hour++) {
    const label = document.createElement("span");
    if ((hour - FIRST_HOUR) % 3 === 0) {
      label.textContent = formatHour(hour).replace(" ", "").toLowerCase().replace("m", "");
    }
    axis.appendChild(label);
  }
  wrapper.appendChild(axis);

  return wrapper;
}

// ---- Add every building to the map ----
for (const building of buildings) {
  addBuilding(building);
}

// ---- TEMPORARY: print coordinates when you click (remove before submitting) ----
map.on("click", function (event) {
  console.log(event.latlng);
});