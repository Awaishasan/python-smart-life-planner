"use strict";

/* =====================================================================
   Smart Life Planner — web UI (web/app/)
   Plain JavaScript, no dependencies. Every number is computed with the
   same formulas as the Python app (services/trip_calculator.py,
   services/feasibility_checker.py, services/trip_optimizer.py,
   services/trip_planner.py, services/budget_manager.py,
   models/budget.py). All costs are ESTIMATES in PKR.
   ===================================================================== */

/* -- Data: exact copy of data/destinations.json ---------------------- */
var DESTINATIONS = [
  { name: "Murree", region: "Punjab", category: "Mountains", transport_cost_per_person: 2000, accommodation_cost_per_room_per_night: 5000, food_cost_per_person_per_day: 1200, activities_cost_per_person: 1500, misc_cost_per_person: 800, room_capacity: 4 },
  { name: "Nathiagali", region: "Khyber Pakhtunkhwa", category: "Mountains", transport_cost_per_person: 2500, accommodation_cost_per_room_per_night: 6000, food_cost_per_person_per_day: 1300, activities_cost_per_person: 1800, misc_cost_per_person: 800, room_capacity: 4 },
  { name: "Swat", region: "Khyber Pakhtunkhwa", category: "Mountains", transport_cost_per_person: 4500, accommodation_cost_per_room_per_night: 7000, food_cost_per_person_per_day: 1400, activities_cost_per_person: 2500, misc_cost_per_person: 1000, room_capacity: 4 },
  { name: "Kalam", region: "Khyber Pakhtunkhwa", category: "Mountains", transport_cost_per_person: 6000, accommodation_cost_per_room_per_night: 8000, food_cost_per_person_per_day: 1500, activities_cost_per_person: 3000, misc_cost_per_person: 1000, room_capacity: 4 },
  { name: "Hunza", region: "Gilgit-Baltistan", category: "Mountains", transport_cost_per_person: 12000, accommodation_cost_per_room_per_night: 10000, food_cost_per_person_per_day: 1800, activities_cost_per_person: 4000, misc_cost_per_person: 1500, room_capacity: 4 },
  { name: "Skardu", region: "Gilgit-Baltistan", category: "Mountains", transport_cost_per_person: 15000, accommodation_cost_per_room_per_night: 12000, food_cost_per_person_per_day: 2000, activities_cost_per_person: 5000, misc_cost_per_person: 1500, room_capacity: 4 },
  { name: "Naran", region: "Khyber Pakhtunkhwa", category: "Lakes & Nature", transport_cost_per_person: 5000, accommodation_cost_per_room_per_night: 7000, food_cost_per_person_per_day: 1400, activities_cost_per_person: 2500, misc_cost_per_person: 1000, room_capacity: 4 },
  { name: "Lahore", region: "Punjab", category: "Historical Places", transport_cost_per_person: 3000, accommodation_cost_per_room_per_night: 8000, food_cost_per_person_per_day: 1600, activities_cost_per_person: 2000, misc_cost_per_person: 800, room_capacity: 4 },
  { name: "Islamabad", region: "Islamabad Capital Territory", category: "Historical Places", transport_cost_per_person: 2500, accommodation_cost_per_room_per_night: 9000, food_cost_per_person_per_day: 1800, activities_cost_per_person: 2000, misc_cost_per_person: 800, room_capacity: 4 },
  { name: "Fairy Meadows", region: "Gilgit-Baltistan", category: "Mountains", transport_cost_per_person: 8000, accommodation_cost_per_room_per_night: 9000, food_cost_per_person_per_day: 1600, activities_cost_per_person: 3500, misc_cost_per_person: 1200, room_capacity: 3 }
];

var TRANSPORT_MULTIPLIERS = { Budget: 1.0, Standard: 1.5, Premium: 2.5 };
var ACCOMMODATION_MULTIPLIERS = { Budget: 1.0, Standard: 1.6, Premium: 2.8 };
var EMERGENCY_ALLOWANCE_PCT = 5.0;
var PREFERENCES = ["Budget", "Standard", "Premium"];
var CATEGORIES = ["Mountains", "Historical Places", "Lakes & Nature"];

var CATEGORY_ACTIVITIES = {
  "Mountains": [
    "Visit scenic viewpoints and enjoy the mountain views",
    "Go for a guided hike on nearby trails",
    "Explore the local bazaar and shop for handicrafts"
  ],
  "Historical Places": [
    "Visit historic forts and monuments",
    "Explore museums and heritage sites",
    "Take a walk through the old city"
  ],
  "Lakes & Nature": [
    "Visit the lake and enjoy the natural scenery",
    "Go boating on the lake",
    "Take a relaxing nature walk"
  ]
};

var DEFAULT_CATEGORIES = {
  "Home & Kitchen": ["Grocery", "Electricity", "Gas", "Water", "Internet", "Rent", "Kitchen Supplies", "Medical", "Transportation", "Emergency Savings", "Other"],
  "Personal Finance": ["Cosmetics / Personal Care", "Fitness / Gym", "Health / Medical", "Shopping", "Clothing", "Food / Restaurants", "Transportation", "Education", "Entertainment", "Investments / Savings", "Other"]
};

var DEVELOPER = {
  app_name: "Smart Life Planner",
  developer_name: "Awais Hassan",
  email: "muhammadawaishassan1@gmail.com",
  github_username: "Awaishasan",
  version: "1.0.0"
};

/* -- Validation (mirrors utils/validators.py, same messages) -------- */
var MAX_TRAVELLERS = 20, MAX_DAYS = 30, MIN_DAYS = 1, MAX_NIGHTS = 30;
var MONTH_RE = /^\d{4}-(0[1-9]|1[0-2])$/;

function parseFloatInput(raw, field) {
  if (raw === null || raw === undefined || String(raw).trim() === "") {
    throw new Error(field + " is empty. Please enter a number.");
  }
  var value = parseFloat(String(raw).trim().replace(/,/g, ""));
  if (isNaN(value)) throw new Error(field + " must be a number, got " + JSON.stringify(raw) + ".");
  return value;
}

function parseIntInput(raw, field) {
  var value = parseFloatInput(raw, field);
  if (value !== Math.trunc(value)) {
    throw new Error(field + " must be a whole number, got " + JSON.stringify(raw) + ".");
  }
  return value;
}

function validatePositiveNumber(value, field) {
  value = parseFloat(value);
  if (isNaN(value) || value <= 0) throw new Error(field + " must be greater than zero, got " + value + ".");
  return value;
}

function validateAmount(value, field) {
  value = parseFloat(value);
  if (isNaN(value) || value < 0) throw new Error(field + " cannot be negative, got " + value + ".");
  return value;
}

function validateTravellers(value) {
  var t = parseIntInput(value, "travellers");
  if (t < 1) throw new Error("Travellers must be at least 1.");
  if (t > MAX_TRAVELLERS) throw new Error("Travellers cannot be more than " + MAX_TRAVELLERS + ".");
  return t;
}

function validateDays(value) {
  var d = parseIntInput(value, "days");
  if (d < MIN_DAYS) throw new Error("Days must be at least " + MIN_DAYS + ".");
  if (d > MAX_DAYS) throw new Error("Days cannot be more than " + MAX_DAYS + ".");
  return d;
}

function validateNights(value, days) {
  var n = parseIntInput(value, "nights");
  if (n < 0) throw new Error("Nights cannot be negative.");
  if (n > days) throw new Error("Nights (" + n + ") cannot be more than days (" + days + ").");
  if (n > MAX_NIGHTS) throw new Error("Nights cannot be more than " + MAX_NIGHTS + ".");
  return n;
}

function validateMonth(value) {
  var month = String(value).trim();
  if (!MONTH_RE.test(month)) {
    throw new Error("Month must be in YYYY-MM form (for example 2026-11), got " + JSON.stringify(value) + ".");
  }
  return month;
}

function validateNonEmptyText(value, field) {
  var text = String(value === null || value === undefined ? "" : value).trim();
  if (!text) throw new Error(field + " cannot be empty.");
  return text;
}

/* -- Pure calculation helpers (mirrors utils/calculations.py) ------- */
function roomsNeeded(travellers, roomCapacity) {
  if (roomCapacity <= 0) throw new Error("Room capacity must be greater than zero.");
  if (travellers <= 0) throw new Error("Travellers must be greater than zero.");
  return Math.max(1, Math.ceil(travellers / roomCapacity));
}

function emergencyAllowance(subtotal, percentage) {
  if (subtotal < 0) throw new Error("Subtotal cannot be negative.");
  if (percentage < 0) throw new Error("Emergency allowance percentage cannot be negative.");
  return subtotal * (percentage / 100.0);
}

/* Python's format "{:,.0f}" rounds half to even; mirror it exactly. */
function roundHalfEven(x) {
  var f = Math.floor(x), d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return (f % 2 === 0) ? f : f + 1;
}

function formatPKR(amount) {
  return "PKR " + roundHalfEven(amount).toLocaleString("en-US");
}

function formatNumber(amount) {
  return roundHalfEven(amount).toLocaleString("en-US");
}

function percentage(part, whole) {
  if (whole === 0) return 0.0;
  return (part / whole) * 100;
}

/* -- Trip cost (mirrors services/trip_calculator.py) ----------------- */
function calculateTrip(destination, travellers, days, nights,
                       transportPreference, accommodationPreference) {
  travellers = validateTravellers(travellers);
  days = validateDays(days);
  nights = validateNights(nights, days);
  if (PREFERENCES.indexOf(transportPreference) === -1) {
    throw new Error("Unknown transport preference " + JSON.stringify(transportPreference) + ". Choose one of: " + PREFERENCES.join(", ") + ".");
  }
  if (PREFERENCES.indexOf(accommodationPreference) === -1) {
    throw new Error("Unknown accommodation preference " + JSON.stringify(accommodationPreference) + ". Choose one of: " + PREFERENCES.join(", ") + ".");
  }

  var transport = destination.transport_cost_per_person * TRANSPORT_MULTIPLIERS[transportPreference] * travellers;
  var rooms = roomsNeeded(travellers, destination.room_capacity);
  var accommodation = 0.0;
  if (nights !== 0) {
    accommodation = destination.accommodation_cost_per_room_per_night * ACCOMMODATION_MULTIPLIERS[accommodationPreference] * rooms * nights;
  }
  var food = destination.food_cost_per_person_per_day * travellers * days;
  var activities = destination.activities_cost_per_person * travellers;
  var misc = destination.misc_cost_per_person * travellers;

  var subtotal = transport + accommodation + food + activities + misc;
  var allowance = emergencyAllowance(subtotal, EMERGENCY_ALLOWANCE_PCT);
  var total = subtotal + allowance;

  return {
    transport: transport,
    accommodation: accommodation,
    food: food,
    activities: activities,
    misc: misc,
    subtotal: subtotal,
    emergency_allowance: allowance,
    emergency_allowance_pct: EMERGENCY_ALLOWANCE_PCT,
    total: total,
    cost_per_person: total / travellers,
    rooms: rooms
  };
}

/* -- Feasibility (mirrors services/feasibility_checker.py) ---------- */
function checkFeasibility(totalCost, budget) {
  totalCost = parseFloat(totalCost);
  budget = parseFloat(budget);
  if (totalCost < budget) return "Within Budget";
  if (totalCost === budget) return "Exactly Within Budget";
  return "Over Budget";
}

function remainingBudget(totalCost, budget) {
  return parseFloat(budget) - parseFloat(totalCost);
}

function shortage(totalCost, budget) {
  return Math.max(0.0, parseFloat(totalCost) - parseFloat(budget));
}

/* -- Optimizer (mirrors services/trip_optimizer.py) ----------------- */
var CHEAPER_COMBOS = [["Budget", "Budget"], ["Budget", "Standard"], ["Standard", "Budget"]];

function totalFor(destination, travellers, days, nights, transportPreference, accommodationPreference) {
  return calculateTrip(destination, travellers, days, nights, transportPreference, accommodationPreference).total;
}

function makeAlternative(type, description, destinationName, travellers, days, nights,
                         travelCategory, transportPreference, accommodationPreference,
                         totalCost, budget, extra) {
  var alt = {
    type: type,
    description: description,
    destination: destinationName,
    travellers: travellers,
    days: days,
    nights: nights,
    travel_category: travelCategory,
    transport_preference: transportPreference,
    accommodation_preference: accommodationPreference,
    total_cost: totalCost,
    remaining_budget: budget - totalCost
  };
  if (extra) {
    for (var k in extra) alt[k] = extra[k];
  }
  return alt;
}

function suggestBudgetIncrease(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference) {
  var total = totalFor(destination, travellers, days, nights, transportPreference, accommodationPreference);
  var short = shortage(total, budget);
  if (short === 0) return [];
  return [makeAlternative(
    "increase_budget",
    "Increase budget to " + formatPKR(total) + " (add " + formatPKR(short) + ")",
    destination.name, travellers, days, nights, travelCategory,
    transportPreference, accommodationPreference, total, budget,
    { required_budget: total, additional_budget: short, remaining_budget: 0.0 })];
}

function suggestFewerTravellers(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference) {
  for (var count = travellers - 1; count >= 1; count--) {
    var total = totalFor(destination, count, days, nights, transportPreference, accommodationPreference);
    if (total <= budget) {
      return [makeAlternative(
        "reduce_travellers",
        "Travel with " + count + " travellers instead of " + travellers,
        destination.name, count, days, nights, travelCategory,
        transportPreference, accommodationPreference, total, budget)];
    }
  }
  return [];
}

function suggestShorterTrip(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference) {
  for (var newDays = days - 1; newDays >= 1; newDays--) {
    for (var newNights = Math.min(nights, newDays); newNights >= 0; newNights--) {
      var total = totalFor(destination, travellers, newDays, newNights, transportPreference, accommodationPreference);
      if (total <= budget) {
        return [makeAlternative(
          "reduce_duration",
          "Shorten the trip to " + newDays + " days and " + newNights + " nights instead of " + days + " days and " + nights + " nights",
          destination.name, travellers, newDays, newNights, travelCategory,
          transportPreference, accommodationPreference, total, budget)];
      }
    }
  }
  return [];
}

function suggestOtherDestinations(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference, allDestinations) {
  var alternatives = [];
  allDestinations.forEach(function (other) {
    if (other.name.toLowerCase() === destination.name.toLowerCase()) return;
    var total = totalFor(other, travellers, days, nights, transportPreference, accommodationPreference);
    if (total <= budget) {
      alternatives.push(makeAlternative(
        "change_destination",
        "Visit " + other.name + " instead of " + destination.name + " - total " + formatPKR(total),
        other.name, travellers, days, nights, travelCategory,
        transportPreference, accommodationPreference, total, budget));
    }
  });
  return alternatives;
}

function suggestCheaperPreferences(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference) {
  var currentProduct = TRANSPORT_MULTIPLIERS[transportPreference] * ACCOMMODATION_MULTIPLIERS[accommodationPreference];
  var alternatives = [];
  CHEAPER_COMBOS.forEach(function (combo) {
    var transport = combo[0], accommodation = combo[1];
    var comboProduct = TRANSPORT_MULTIPLIERS[transport] * ACCOMMODATION_MULTIPLIERS[accommodation];
    if (comboProduct >= currentProduct) return;
    var total = totalFor(destination, travellers, days, nights, transport, accommodation);
    if (total <= budget) {
      var newCategory = (transport === "Budget" && accommodation === "Budget") ? "Budget" : travelCategory;
      alternatives.push(makeAlternative(
        "adjust_preferences",
        "Switch to " + transport + " transport and " + accommodation + " accommodation",
        destination.name, travellers, days, nights, newCategory,
        transport, accommodation, total, budget));
    }
  });
  return alternatives;
}

function suggestAlternatives(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference, allDestinations) {
  var alternatives = [];
  alternatives = alternatives.concat(suggestBudgetIncrease(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference));
  alternatives = alternatives.concat(suggestFewerTravellers(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference));
  alternatives = alternatives.concat(suggestShorterTrip(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference));
  alternatives = alternatives.concat(suggestOtherDestinations(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference, allDestinations));
  alternatives = alternatives.concat(suggestCheaperPreferences(destination, travellers, days, nights, budget, travelCategory, transportPreference, accommodationPreference));
  /* Ranking: same destination first, then more travellers, then more
     days, then lower total cost. (Array.sort is stable, like Python's.) */
  alternatives.sort(function (a, b) {
    var aSame = (a.destination === destination.name) ? 0 : 1;
    var bSame = (b.destination === destination.name) ? 0 : 1;
    if (aSame !== bSame) return aSame - bSame;
    if (a.travellers !== b.travellers) return b.travellers - a.travellers;
    if (a.days !== b.days) return b.days - a.days;
    return a.total_cost - b.total_cost;
  });
  return alternatives;
}

/* -- Itinerary (mirrors services/trip_planner.py) ------------------- */
function findDestination(name) {
  if (name === null || name === undefined) return null;
  var wanted = String(name).trim().toLowerCase();
  if (!wanted) return null;
  for (var i = 0; i < DESTINATIONS.length; i++) {
    if (DESTINATIONS[i].name.toLowerCase() === wanted) return DESTINATIONS[i];
  }
  return null;
}

function categoryLines(category, name, region) {
  var activities = CATEGORY_ACTIVITIES[category];
  if (!activities) {
    return ["Enjoy sightseeing and local activities in " + name,
            "Explore the area at a relaxed pace"];
  }
  var lines = activities.slice();
  if (region) lines.push("Experience the culture and food of " + region);
  return lines;
}

function generateItinerary(plan) {
  var destination = findDestination(plan.destination_name);
  var region = destination ? destination.region : "";
  var category = destination ? destination.category : "";
  var name = plan.destination_name;
  var city = plan.departure_city;

  function place() {
    return region ? name + " (" + region + ")" : name;
  }

  var itinerary = [];
  if (plan.days === 1) {
    var details = [
      "Depart from " + city + " in the morning and travel to " + place(),
      "Arrive in " + name + " and enjoy sightseeing"
    ];
    details = details.concat(categoryLines(category, name, region));
    details.push("Return journey to " + city + " in the evening");
    if (plan.nights === 0) {
      details.push("Day trip - return to " + city + " the same evening");
    }
    itinerary.push({ day: 1, title: "Day trip to " + name, details: details });
    return itinerary;
  }

  var day1 = [
    "Depart from " + city + " in the morning",
    "Travel to " + place(),
    "Arrive in " + name + " and settle in"
  ];
  if (plan.nights > 0) {
    day1.push("Check in to the hotel");
    day1.push("Evening leisure - explore the nearby area");
  } else {
    day1.push("Day trip - return to " + city + " the same evening");
  }
  itinerary.push({ day: 1, title: "Departure from " + city + " - arrival in " + name, details: day1 });

  for (var day = 2; day < plan.days; day++) {
    itinerary.push({
      day: day,
      title: "Explore " + name + " - Day " + day,
      details: categoryLines(category, name, region)
    });
  }

  var last = [];
  if (plan.nights > 0) last.push("Check out from the hotel");
  last.push("Last sightseeing around " + name);
  last.push("Return journey to " + city);
  itinerary.push({ day: plan.days, title: "Return to " + city, details: last });

  return itinerary;
}

/* Build a full plan object (draft) from form values, like
   TripPlanner.create_plan() + _refresh(). */
function buildPlan(values) {
  var destination = findDestination(values.destination_name);
  if (!destination) throw new Error("Unknown destination: " + JSON.stringify(values.destination_name) + ".");
  var plan = {
    destination_name: destination.name,
    departure_city: validateNonEmptyText(values.departure_city, "departure_city"),
    travellers: validateTravellers(values.travellers),
    days: validateDays(values.days),
    nights: validateNights(values.nights, validateDays(values.days)),
    budget: validatePositiveNumber(values.budget, "budget"),
    travel_category: values.travel_category,
    transport_preference: values.transport_preference,
    accommodation_preference: values.accommodation_preference,
    status: "draft"
  };
  if (PREFERENCES.indexOf(plan.travel_category) === -1) {
    throw new Error("Invalid choice " + JSON.stringify(plan.travel_category) + ". Please choose one of: " + PREFERENCES.join(", ") + ".");
  }
  plan.cost_breakdown = calculateTrip(destination, plan.travellers, plan.days, plan.nights,
                                      plan.transport_preference, plan.accommodation_preference);
  plan.feasibility = checkFeasibility(plan.cost_breakdown.total, plan.budget);
  plan.itinerary = generateItinerary(plan);
  return plan;
}

/* -- Budget logic (mirrors models/budget.py + services/budget_manager.py) */
function newHexId() {
  var hex = "0123456789abcdef", out = "";
  var bytes = new Uint8Array(12);
  if (typeof crypto !== "undefined" && crypto.getRandomValues) {
    crypto.getRandomValues(bytes);
    for (var i = 0; i < 12; i++) out += hex[bytes[i] % 16];
  } else {
    for (var j = 0; j < 12; j++) out += hex[Math.floor(Math.random() * 16)];
  }
  return out;
}

function todayISO() {
  var d = new Date();
  return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
}

function createBudget(month, budgetType, totalAmount) {
  month = validateMonth(month);
  if (DEFAULT_CATEGORIES[budgetType] === undefined) {
    throw new Error("Budget type must be one of: Home & Kitchen, Personal Finance, got " + JSON.stringify(budgetType) + ".");
  }
  totalAmount = validatePositiveNumber(totalAmount, "total_amount");
  var categoriesPlanned = {};
  DEFAULT_CATEGORIES[budgetType].forEach(function (c) { categoriesPlanned[c] = 0.0; });
  return {
    budget_id: newHexId(),
    month: month,
    budget_type: budgetType,
    total_amount: totalAmount,
    categories_planned: categoriesPlanned,
    expenses: [],
    created_at: new Date().toISOString().slice(0, 19)
  };
}

function totalPlanned(budget) {
  var sum = 0;
  for (var k in budget.categories_planned) sum += budget.categories_planned[k];
  return sum;
}

function totalActual(budget) {
  return budget.expenses.reduce(function (s, e) { return s + e.amount; }, 0);
}

function categoryActual(budget, category) {
  return budget.expenses.reduce(function (s, e) { return e.category === category ? s + e.amount : s; }, 0);
}

function categoryDifference(budget, category) {
  return (budget.categories_planned[category] || 0.0) - categoryActual(budget, category);
}

function overspendingCategories(budget) {
  var out = [];
  for (var c in budget.categories_planned) {
    if (categoryActual(budget, c) > budget.categories_planned[c]) out.push(c);
  }
  return out;
}

function categorySummary(budget) {
  var names = Object.keys(budget.categories_planned);
  budget.expenses.forEach(function (e) {
    if (names.indexOf(e.category) === -1) names.push(e.category);
  });
  return names.map(function (name) {
    return {
      category: name,
      planned: budget.categories_planned[name] || 0.0,
      actual: categoryActual(budget, name),
      difference: categoryDifference(budget, name)
    };
  });
}

function monthlySummary(budget) {
  var planned = totalPlanned(budget);
  var actual = totalActual(budget);
  var remaining = budget.total_amount - actual;
  var savings = remaining;
  var savingsPct = budget.total_amount <= 0 ? 0.0 : (savings / budget.total_amount) * 100;
  return {
    month: budget.month,
    budget_type: budget.budget_type,
    total_amount: budget.total_amount,
    total_planned: planned,
    total_actual: actual,
    remaining: remaining,
    savings: savings,
    savings_percentage: savingsPct,
    unallocated: budget.total_amount - planned,
    overspending: overspendingCategories(budget)
  };
}

function setPlanned(budget, category, amount) {
  if (budget.categories_planned[category] === undefined) {
    throw new Error("Category " + JSON.stringify(category) + " does not exist. Use add_category first.");
  }
  amount = validateAmount(amount, "planned amount");
  var newTotal = totalPlanned(budget) - budget.categories_planned[category] + amount;
  if (newTotal > budget.total_amount) {
    throw new Error("Total planned (" + formatNumber(newTotal) + ") would exceed the budget total (" + formatNumber(budget.total_amount) + ").");
  }
  budget.categories_planned[category] = amount;
}

function addCategory(budget, category, planned) {
  category = validateNonEmptyText(category, "category");
  if (budget.categories_planned[category] !== undefined) {
    throw new Error("Category " + JSON.stringify(category) + " already exists in this budget.");
  }
  planned = planned === undefined ? 0.0 : validateAmount(planned, "planned amount");
  budget.categories_planned[category] = planned;
}

function renameCategory(budget, oldName, newName) {
  if (budget.categories_planned[oldName] === undefined) {
    throw new Error("Category " + JSON.stringify(oldName) + " does not exist.");
  }
  newName = validateNonEmptyText(newName, "new category name");
  if (newName !== oldName && budget.categories_planned[newName] !== undefined) {
    throw new Error("Category " + JSON.stringify(newName) + " already exists in this budget.");
  }
  if (newName === oldName) return;
  var planned = budget.categories_planned[oldName];
  delete budget.categories_planned[oldName];
  budget.categories_planned[newName] = planned;
  budget.expenses.forEach(function (e) { if (e.category === oldName) e.category = newName; });
}

function removeCategory(budget, category) {
  if (budget.categories_planned[category] === undefined) {
    throw new Error("Category " + JSON.stringify(category) + " does not exist.");
  }
  delete budget.categories_planned[category];
  /* Expenses keep their label, exactly like the Python app. */
}

function ensureCategory(budget, category) {
  if (budget.categories_planned[category] === undefined) {
    budget.categories_planned[category] = 0.0;
  }
}

function addExpense(budget, category, description, amount, date) {
  category = validateNonEmptyText(category, "category");
  amount = validateAmount(amount, "amount");
  description = validateNonEmptyText(description, "description");
  if (!date) date = todayISO();
  ensureCategory(budget, category);
  var expense = { expense_id: newHexId(), category: category, description: description, amount: amount, date: date };
  budget.expenses.push(expense);
  return expense;
}

function updateExpense(budget, expenseId, fields) {
  var expense = null;
  budget.expenses.forEach(function (e) { if (e.expense_id === expenseId) expense = e; });
  if (!expense) throw new Error("No expense with id " + JSON.stringify(expenseId) + ".");
  if (fields.category !== undefined && fields.category !== null) {
    var category = validateNonEmptyText(fields.category, "category");
    ensureCategory(budget, category);
    expense.category = category;
  }
  if (fields.description !== undefined && fields.description !== null) {
    expense.description = validateNonEmptyText(fields.description, "description");
  }
  if (fields.amount !== undefined && fields.amount !== null) {
    expense.amount = validateAmount(fields.amount, "amount");
  }
  if (fields.date) expense.date = fields.date;
  return expense;
}

function deleteExpense(budget, expenseId) {
  for (var i = 0; i < budget.expenses.length; i++) {
    if (budget.expenses[i].expense_id === expenseId) {
      budget.expenses.splice(i, 1);
      return true;
    }
  }
  return false;
}

/* -- Storage (localStorage, so data survives reloads) ---------------- */
var STORE_KEY = "smart-life-planner-v1";

function loadStore() {
  try {
    var raw = localStorage.getItem(STORE_KEY);
    if (!raw) return { trips: [], budgets: [], reports: [] };
    var data = JSON.parse(raw);
    return { trips: data.trips || [], budgets: data.budgets || [], reports: data.reports || [] };
  } catch (e) {
    return { trips: [], budgets: [], reports: [] };
  }
}

function saveStore(store) {
  localStorage.setItem(STORE_KEY, JSON.stringify(store));
}

var store = loadStore();

/* -- Reports (mirrors services/report_generator.py ids) -------------- */
function newReportId(kind) {
  if (kind !== "trip" && kind !== "budget") {
    throw new Error("Report kind must be 'trip' or 'budget', got " + JSON.stringify(kind) + ".");
  }
  var d = new Date();
  var stamp = d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0");
  var hex = "0123456789ABCDEF", suffix = "";
  for (var i = 0; i < 4; i++) suffix += hex[Math.floor(Math.random() * 16)];
  return "SLP-" + kind.toUpperCase() + "-" + stamp + "-" + suffix;
}

function nowStamp() {
  return new Date().toISOString().slice(0, 19);
}

function developerFooter() {
  return "Developed by " + DEVELOPER.developer_name + " | GitHub: " + DEVELOPER.github_username + " | " + DEVELOPER.email;
}

function tripReportText(plan, reportId) {
  var b = plan.cost_breakdown;
  var lines = [];
  lines.push("Smart Life Planner");
  lines.push("Pakistan Trip Plan");
  lines.push("Report ID: " + reportId);
  lines.push("Generated on: " + nowStamp());
  lines.push("");
  lines.push("Destination: " + plan.destination_name + " (" + plan.departure_city + " -> " + plan.destination_name + ")");
  lines.push("Travellers: " + plan.travellers + " | Days: " + plan.days + " | Nights: " + plan.nights + " | Category: " + plan.travel_category);
  lines.push("Transport: " + plan.transport_preference + " | Accommodation: " + plan.accommodation_preference);
  lines.push("");
  lines.push("Cost breakdown (PKR, estimates):");
  lines.push("  Transport                   " + formatPKR(b.transport));
  lines.push("  Accommodation               " + formatPKR(b.accommodation));
  lines.push("  Food                        " + formatPKR(b.food));
  lines.push("  Activities                  " + formatPKR(b.activities));
  lines.push("  Miscellaneous               " + formatPKR(b.misc));
  lines.push("  Subtotal                    " + formatPKR(b.subtotal));
  lines.push("  Emergency allowance (5%)    " + formatPKR(b.emergency_allowance));
  lines.push("  TOTAL ESTIMATED COST        " + formatPKR(b.total));
  lines.push("");
  lines.push("  Cost per person: " + formatPKR(b.cost_per_person) + " | Rooms needed: " + b.rooms);
  lines.push("  Budget: " + formatPKR(plan.budget));
  lines.push("  Remaining budget: " + formatPKR(remainingBudget(b.total, plan.budget)));
  lines.push("  Feasibility: " + plan.feasibility);
  lines.push("  Note: all costs are estimates, not guaranteed prices.");
  lines.push("");
  lines.push("Day-wise itinerary:");
  plan.itinerary.forEach(function (day) {
    lines.push("  Day " + day.day + " - " + day.title);
    day.details.forEach(function (d) { lines.push("    - " + d); });
  });
  lines.push("");
  lines.push(developerFooter());
  return lines.join("\n");
}

function budgetReportText(budget, summary, reportId) {
  var lines = [];
  lines.push("Smart Life Planner");
  lines.push("Monthly Financial Report");
  lines.push("Report ID: " + reportId);
  lines.push("Generated on: " + nowStamp());
  lines.push("");
  lines.push("Month: " + budget.month + " | Type: " + budget.budget_type);
  lines.push("Total amount: " + formatPKR(budget.total_amount));
  lines.push("");
  lines.push("Category-wise planned / actual:");
  categorySummary(budget).forEach(function (row) {
    lines.push("  " + row.category + ": planned " + formatPKR(row.planned) +
               ", actual " + formatPKR(row.actual) +
               ", difference " + formatPKR(row.difference));
  });
  lines.push("");
  lines.push("Summary:");
  lines.push("  Total planned: " + formatPKR(summary.total_planned));
  lines.push("  Total actual: " + formatPKR(summary.total_actual));
  lines.push("  Remaining balance: " + formatPKR(summary.remaining));
  lines.push("  Savings: " + formatPKR(summary.savings) + " (" + summary.savings_percentage.toFixed(1) + "%)");
  lines.push("  Unallocated: " + formatPKR(summary.unallocated));
  if (summary.overspending.length) {
    lines.push("  Overspending in: " + summary.overspending.join(", "));
  } else {
    lines.push("  Overspending in: none");
  }
  lines.push("");
  lines.push(developerFooter());
  return lines.join("\n");
}

function downloadText(filename, text) {
  var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  var url = URL.createObjectURL(blob);
  var a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
}

/* -- Small DOM helpers ------------------------------------------------ */
function esc(s) {
  return String(s === null || s === undefined ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function el(id) { return document.getElementById(id); }

function showError(boxId, message) {
  var box = el(boxId);
  if (!box) return;
  if (message) {
    box.textContent = message;
    box.style.display = "block";
  } else {
    box.textContent = "";
    box.style.display = "none";
  }
}

/* Export pure logic for the node test harness (no-ops in the browser). */
if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    DESTINATIONS: DESTINATIONS,
    calculateTrip: calculateTrip,
    checkFeasibility: checkFeasibility,
    remainingBudget: remainingBudget,
    shortage: shortage,
    suggestAlternatives: suggestAlternatives,
    generateItinerary: generateItinerary,
    buildPlan: buildPlan,
    formatPKR: formatPKR,
    createBudget: createBudget,
    setPlanned: setPlanned,
    addCategory: addCategory,
    renameCategory: renameCategory,
    removeCategory: removeCategory,
    addExpense: addExpense,
    updateExpense: updateExpense,
    deleteExpense: deleteExpense,
    monthlySummary: monthlySummary,
    categorySummary: categorySummary,
    validateMonth: validateMonth,
    newReportId: newReportId
  };
}

/* =====================================================================
   UI wiring (browser only; skipped when loaded under node).
   ===================================================================== */
if (typeof document !== "undefined") {

var currentPlan = null;      /* last valid plan shown by the trip form */
var modifyingTripId = null;  /* id of the saved trip being modified */
var openBudgetId = null;     /* id of the budget open in Budget Manager */
var editingExpenseId = null; /* id of the expense being edited */

function optionList(select, values, selected) {
  select.innerHTML = values.map(function (v) {
    return '<option value="' + esc(v) + '"' + (v === selected ? " selected" : "") + ">" + esc(v) + "</option>";
  }).join("");
}

function fillDestinationSelect() {
  var filter = el("trip-category").value;
  var list = DESTINATIONS.filter(function (d) {
    return filter === "Any" || d.category === filter;
  });
  var sel = el("trip-destination");
  var current = sel.value;
  sel.innerHTML = list.map(function (d) {
    return '<option value="' + esc(d.name) + '">' + esc(d.name) + " (" + esc(d.region) + ", " + esc(d.category) + ")</option>";
  }).join("");
  if (list.some(function (d) { return d.name === current; })) {
    sel.value = current;
  }
}

function readTripForm() {
  return {
    destination_name: el("trip-destination").value,
    departure_city: el("trip-departure").value,
    travellers: el("trip-travellers").value,
    days: el("trip-days").value,
    nights: el("trip-nights").value,
    budget: el("trip-budget").value,
    travel_category: el("trip-category-pref").value,
    transport_preference: el("trip-transport").value,
    accommodation_preference: el("trip-accommodation").value
  };
}

function setTripForm(values) {
  fillDestinationSelect();
  el("trip-destination").value = values.destination_name;
  el("trip-departure").value = values.departure_city;
  el("trip-travellers").value = values.travellers;
  el("trip-days").value = values.days;
  el("trip-nights").value = values.nights;
  el("trip-budget").value = values.budget;
  el("trip-category-pref").value = values.travel_category;
  el("trip-transport").value = values.transport_preference;
  el("trip-accommodation").value = values.accommodation_preference;
}

function feasibilityClass(verdict) {
  if (verdict === "Within Budget") return "ok";
  if (verdict === "Exactly Within Budget") return "warn";
  return "bad";
}

function renderPlan(plan) {
  var b = plan.cost_breakdown;
  var dest = findDestination(plan.destination_name);
  var html = "";
  html += '<h3>' + esc(plan.destination_name) + " (" + esc(plan.departure_city) + " &rarr; " + esc(plan.destination_name) + ")</h3>";
  html += "<p>" + esc(plan.travellers) + " travellers | " + esc(plan.days) + " days | " + esc(plan.nights) + " nights | " +
          esc(plan.travel_category) + " | Transport: " + esc(plan.transport_preference) +
          " | Accommodation: " + esc(plan.accommodation_preference) + "</p>";
  html += '<table class="breakdown"><tbody>';
  html += "<tr><td>Transport</td><td>" + formatPKR(b.transport) + "</td></tr>";
  html += "<tr><td>Accommodation</td><td>" + formatPKR(b.accommodation) + "</td></tr>";
  html += "<tr><td>Food</td><td>" + formatPKR(b.food) + "</td></tr>";
  html += "<tr><td>Activities</td><td>" + formatPKR(b.activities) + "</td></tr>";
  html += "<tr><td>Miscellaneous</td><td>" + formatPKR(b.misc) + "</td></tr>";
  html += "<tr><td>Subtotal</td><td>" + formatPKR(b.subtotal) + "</td></tr>";
  html += "<tr><td>Emergency allowance (5%)</td><td>" + formatPKR(b.emergency_allowance) + "</td></tr>";
  html += '<tr class="total"><td>Total estimated cost</td><td>' + formatPKR(b.total) + "</td></tr>";
  html += "</tbody></table>";
  html += "<p>Cost per person: <strong>" + formatPKR(b.cost_per_person) + "</strong> | Rooms needed: <strong>" + b.rooms + "</strong></p>";
  var verdict = plan.feasibility;
  var extra = "";
  if (verdict === "Within Budget") {
    extra = "Remaining budget: " + formatPKR(remainingBudget(b.total, plan.budget));
  } else if (verdict === "Exactly Within Budget") {
    extra = "Remaining budget: PKR 0";
  } else {
    extra = "Shortage: " + formatPKR(shortage(b.total, plan.budget));
  }
  html += '<p><span class="badge ' + feasibilityClass(verdict) + '">' + esc(verdict) + "</span> " + esc(extra) + "</p>";
  html += "<p>Budget: " + formatPKR(plan.budget) + "</p>";
  html += "<p class=\"note\">All costs are estimates in PKR, not guaranteed prices.</p>";
  el("trip-result").innerHTML = html;
  el("trip-result").style.display = "block";

  /* Alternatives: only when over budget. */
  var altBox = el("trip-alternatives");
  if (verdict === "Over Budget" && dest) {
    var alts = suggestAlternatives(dest, plan.travellers, plan.days, plan.nights, plan.budget,
                                    plan.travel_category, plan.transport_preference,
                                    plan.accommodation_preference, DESTINATIONS);
    if (alts.length) {
      var ahtml = "<h3>Cheaper alternatives</h3><ul class=\"alternatives\">";
      alts.forEach(function (alt, i) {
        ahtml += '<li><div><strong>' + esc(alt.description) + "</strong><br>" +
                 "Total: " + formatPKR(alt.total_cost) + " | Remaining: " + formatPKR(alt.remaining_budget) +
                 "</div>" +
                 '<button type="button" class="apply-alt" data-alt="' + i + '">Apply</button></li>';
      });
      ahtml += "</ul>";
      altBox.innerHTML = ahtml;
      altBox.style.display = "block";
      altBox.querySelectorAll(".apply-alt").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var alt = alts[parseInt(btn.getAttribute("data-alt"), 10)];
          applyAlternative(alt);
        });
      });
    } else {
      altBox.innerHTML = "<h3>Cheaper alternatives</h3><p>No cheaper alternative fits this budget.</p>";
      altBox.style.display = "block";
    }
  } else {
    altBox.innerHTML = "";
    altBox.style.display = "none";
  }

  /* Itinerary. */
  var ithtml = "<h3>Day-wise itinerary</h3>";
  plan.itinerary.forEach(function (day) {
    ithtml += "<details><summary>Day " + day.day + " — " + esc(day.title) + "</summary><ul>";
    day.details.forEach(function (d) { ithtml += "<li>" + esc(d) + "</li>"; });
    ithtml += "</ul></details>";
  });
  el("trip-itinerary").innerHTML = ithtml;
  el("trip-itinerary").style.display = "block";

  /* Save / modify controls. */
  if (modifyingTripId) {
    el("trip-save").style.display = "none";
    el("trip-modify-actions").style.display = "block";
  } else {
    el("trip-save").style.display = "inline-block";
    el("trip-modify-actions").style.display = "none";
  }
}

function recalculateTrip() {
  showError("trip-error", null);
  el("trip-result").style.display = "none";
  el("trip-alternatives").style.display = "none";
  el("trip-itinerary").style.display = "none";
  el("trip-save").style.display = "none";
  el("trip-modify-actions").style.display = "none";
  try {
    var plan = buildPlan(readTripForm());
    currentPlan = plan;
    renderPlan(plan);
  } catch (e) {
    currentPlan = null;
    showError("trip-error", e.message);
  }
}

function applyAlternative(alt) {
  setTripForm({
    destination_name: alt.destination,
    departure_city: el("trip-departure").value,
    travellers: alt.travellers,
    days: alt.days,
    nights: alt.nights,
    budget: alt.type === "increase_budget" ? alt.required_budget : el("trip-budget").value,
    travel_category: alt.travel_category,
    transport_preference: alt.transport_preference,
    accommodation_preference: alt.accommodation_preference
  });
  recalculateTrip();
  el("trip-result").scrollIntoView({ behavior: "smooth", block: "start" });
}

function saveCurrentTrip() {
  if (!currentPlan) return;
  var trip = {
    id: newHexId(),
    destination_name: currentPlan.destination_name,
    departure_city: currentPlan.departure_city,
    travellers: currentPlan.travellers,
    days: currentPlan.days,
    nights: currentPlan.nights,
    budget: currentPlan.budget,
    travel_category: currentPlan.travel_category,
    transport_preference: currentPlan.transport_preference,
    accommodation_preference: currentPlan.accommodation_preference,
    status: "confirmed",
    cost_breakdown: currentPlan.cost_breakdown,
    feasibility: currentPlan.feasibility,
    itinerary: currentPlan.itinerary,
    created_at: nowStamp()
  };
  store.trips.push(trip);
  saveStore(store);
  renderReports();
  alert("Trip saved. Find it under Previous Reports (3).");
}

function startModifyTrip(tripId) {
  var trip = null;
  store.trips.forEach(function (t) { if (t.id === tripId) trip = t; });
  if (!trip) return;
  modifyingTripId = tripId;
  switchView("trip");
  el("trip-modify-banner").style.display = "block";
  el("trip-modify-banner").textContent =
    "Modifying saved trip: " + trip.destination_name + " (" + trip.created_at + "). " +
    "Change anything below — the new cost is previewed first. Confirm applies it, Cancel discards it.";
  setTripForm(trip);
  recalculateTrip();
  window.scrollTo(0, 0);
}

function confirmModifyTrip() {
  if (!modifyingTripId || !currentPlan) return;
  for (var i = 0; i < store.trips.length; i++) {
    if (store.trips[i].id === modifyingTripId) {
      var old = store.trips[i];
      store.trips[i] = {
        id: old.id,
        destination_name: currentPlan.destination_name,
        departure_city: currentPlan.departure_city,
        travellers: currentPlan.travellers,
        days: currentPlan.days,
        nights: currentPlan.nights,
        budget: currentPlan.budget,
        travel_category: currentPlan.travel_category,
        transport_preference: currentPlan.transport_preference,
        accommodation_preference: currentPlan.accommodation_preference,
        status: "confirmed",
        cost_breakdown: currentPlan.cost_breakdown,
        feasibility: currentPlan.feasibility,
        itinerary: currentPlan.itinerary,
        created_at: old.created_at
      };
      break;
    }
  }
  saveStore(store);
  var id = modifyingTripId;
  modifyingTripId = null;
  el("trip-modify-banner").style.display = "none";
  renderReports();
  recalculateTrip();
  alert("Saved trip updated.");
  return id;
}

function cancelModifyTrip() {
  modifyingTripId = null;
  el("trip-modify-banner").style.display = "none";
  setTripForm({
    destination_name: "Hunza", departure_city: "Islamabad", travellers: 4,
    days: 5, nights: 4, budget: 300000, travel_category: "Standard",
    transport_preference: "Standard", accommodation_preference: "Standard"
  });
  recalculateTrip();
}

/* -- Budget Manager UI -------------------------------------------------- */
function openBudget(id) {
  openBudgetId = id;
  editingExpenseId = null;
  renderBudgets();
}

function renderBudgets() {
  var listBox = el("budget-list");
  if (!store.budgets.length) {
    listBox.innerHTML = "<p>No budgets yet. Create one above.</p>";
  } else {
    var html = "<table><thead><tr><th>Month</th><th>Type</th><th>Total</th><th>Planned</th><th>Actual</th><th>Remaining</th><th></th></tr></thead><tbody>";
    store.budgets.forEach(function (b) {
      var s = monthlySummary(b);
      html += "<tr><td>" + esc(b.month) + "</td><td>" + esc(b.budget_type) + "</td>" +
              "<td>" + formatPKR(b.total_amount) + "</td>" +
              "<td>" + formatPKR(s.total_planned) + "</td>" +
              "<td>" + formatPKR(s.total_actual) + "</td>" +
              "<td>" + formatPKR(s.remaining) + "</td>" +
              '<td><button type="button" data-open="' + b.budget_id + '">Open</button> ' +
              '<button type="button" data-del-budget="' + b.budget_id + '">Delete</button></td></tr>';
    });
    html += "</tbody></table>";
    listBox.innerHTML = html;
    listBox.querySelectorAll("[data-open]").forEach(function (btn) {
      btn.addEventListener("click", function () { openBudget(btn.getAttribute("data-open")); });
    });
    listBox.querySelectorAll("[data-del-budget]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = btn.getAttribute("data-del-budget");
        if (!confirm("Delete this budget and all its expenses?")) return;
        store.budgets = store.budgets.filter(function (b) { return b.budget_id !== id; });
        if (openBudgetId === id) openBudgetId = null;
        saveStore(store);
        renderBudgets();
      });
    });
  }

  var detail = el("budget-detail");
  var budget = null;
  store.budgets.forEach(function (b) { if (b.budget_id === openBudgetId) budget = b; });
  if (!budget) {
    detail.innerHTML = "";
    detail.style.display = "none";
    return;
  }
  var s = monthlySummary(budget);
  var html = "<h3>" + esc(budget.month) + " — " + esc(budget.budget_type) + "</h3>";
  html += '<div class="summary-cards">';
  html += "<div><span>Total</span><strong>" + formatPKR(s.total_amount) + "</strong></div>";
  html += "<div><span>Planned</span><strong>" + formatPKR(s.total_planned) + "</strong></div>";
  html += "<div><span>Actual</span><strong>" + formatPKR(s.total_actual) + "</strong></div>";
  html += "<div><span>Remaining</span><strong>" + formatPKR(s.remaining) + "</strong></div>";
  html += "<div><span>Savings</span><strong>" + formatPKR(s.savings) + " (" + s.savings_percentage.toFixed(1) + "%)</strong></div>";
  html += "<div><span>Unallocated</span><strong>" + formatPKR(s.unallocated) + "</strong></div>";
  html += "</div>";
  if (s.overspending.length) {
    html += '<p class="alert">Overspending in: ' + s.overspending.map(esc).join(", ") + "</p>";
  }

  html += "<h4>Categories</h4><table><thead><tr><th>Category</th><th>Planned</th><th>Actual</th><th>Difference</th><th></th></tr></thead><tbody>";
  categorySummary(budget).forEach(function (row) {
    var over = row.actual > row.planned;
    html += "<tr" + (over ? ' class="over"' : "") + "><td>" + esc(row.category) + (over ? " ⚠ overspent" : "") + "</td>" +
            "<td>" + formatPKR(row.planned) + "</td>" +
            "<td>" + formatPKR(row.actual) + "</td>" +
            "<td>" + formatPKR(row.difference) + "</td>" +
            '<td><button type="button" data-rename="' + esc(row.category) + '">Rename</button> ' +
            (budget.categories_planned[row.category] !== undefined
              ? '<button type="button" data-remove-cat="' + esc(row.category) + '">Remove</button>'
              : "") + "</td></tr>";
  });
  html += "</tbody></table>";

  html += '<h4>Set planned amount</h4><div class="inline-form">' +
          '<select id="planned-category">' +
          Object.keys(budget.categories_planned).map(function (c) {
            return '<option value="' + esc(c) + '">' + esc(c) + "</option>";
          }).join("") + "</select>" +
          '<input id="planned-amount" type="number" min="0" step="any" placeholder="Planned (PKR)">' +
          '<button type="button" id="set-planned-btn">Set planned</button></div>' +
          '<p class="error" id="planned-error" style="display:none"></p>';

  html += '<h4>Add category</h4><div class="inline-form">' +
          '<input id="new-category-name" type="text" placeholder="Category name">' +
          '<input id="new-category-planned" type="number" min="0" step="any" placeholder="Planned (PKR, optional)">' +
          '<button type="button" id="add-category-btn">Add category</button></div>' +
          '<p class="error" id="category-error" style="display:none"></p>';

  html += '<h4>Add expense</h4><div class="inline-form">' +
          '<select id="expense-category">' +
          Object.keys(budget.categories_planned).map(function (c) {
            return '<option value="' + esc(c) + '">' + esc(c) + "</option>";
          }).join("") +
          '<option value="__new__">+ New category…</option></select>' +
          '<input id="expense-new-category" type="text" placeholder="New category name" style="display:none">' +
          '<input id="expense-description" type="text" placeholder="Description">' +
          '<input id="expense-amount" type="number" min="0" step="any" placeholder="Amount (PKR)">' +
          '<input id="expense-date" type="date">' +
          '<button type="button" id="add-expense-btn">Add expense</button></div>' +
          '<p class="error" id="expense-error" style="display:none"></p>';

  html += "<h4>Expenses</h4>";
  if (!budget.expenses.length) {
    html += "<p>No expenses yet.</p>";
  } else {
    html += "<table><thead><tr><th>Date</th><th>Category</th><th>Description</th><th>Amount</th><th></th></tr></thead><tbody>";
    budget.expenses.forEach(function (e) {
      html += "<tr><td>" + esc(e.date) + "</td><td>" + esc(e.category) + "</td><td>" + esc(e.description) + "</td><td>" + formatPKR(e.amount) + "</td>" +
              '<td><button type="button" data-edit-expense="' + e.expense_id + '">Edit</button> ' +
              '<button type="button" data-del-expense="' + e.expense_id + '">Delete</button></td></tr>';
    });
    html += "</tbody></table>";
  }
  html += '<p><button type="button" id="budget-report-btn">Generate monthly report (.txt)</button></p>' +
          '<p class="note">Reports download as formatted .txt files in this web UI (the Python app generates PDF reports).</p>';

  detail.innerHTML = html;
  detail.style.display = "block";

  el("expense-date").value = todayISO();
  el("expense-category").addEventListener("change", function () {
    el("expense-new-category").style.display = el("expense-category").value === "__new__" ? "inline-block" : "none";
  });

  el("set-planned-btn").addEventListener("click", function () {
    try {
      setPlanned(budget, el("planned-category").value, el("planned-amount").value);
      saveStore(store);
      renderBudgets();
    } catch (e) { showError("planned-error", e.message); }
  });

  el("add-category-btn").addEventListener("click", function () {
    try {
      var planned = el("new-category-planned").value;
      addCategory(budget, el("new-category-name").value, planned === "" ? 0.0 : planned);
      saveStore(store);
      renderBudgets();
    } catch (e) { showError("category-error", e.message); }
  });

  el("add-expense-btn").addEventListener("click", function () {
    try {
      var cat = el("expense-category").value;
      if (cat === "__new__") cat = el("expense-new-category").value;
      addExpense(budget, cat, el("expense-description").value, el("expense-amount").value, el("expense-date").value);
      saveStore(store);
      renderBudgets();
    } catch (e) { showError("expense-error", e.message); }
  });

  detail.querySelectorAll("[data-rename]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var oldName = btn.getAttribute("data-rename");
      var newName = prompt("Rename category '" + oldName + "' to:", oldName);
      if (newName === null) return;
      try {
        renameCategory(budget, oldName, newName);
        saveStore(store);
        renderBudgets();
      } catch (e) { alert(e.message); }
    });
  });

  detail.querySelectorAll("[data-remove-cat]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var cat = btn.getAttribute("data-remove-cat");
      if (!confirm("Remove planned entry for '" + cat + "'? Its expenses keep the category label.")) return;
      try {
        removeCategory(budget, cat);
        saveStore(store);
        renderBudgets();
      } catch (e) { alert(e.message); }
    });
  });

  detail.querySelectorAll("[data-edit-expense]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var id = btn.getAttribute("data-edit-expense");
      var exp = null;
      budget.expenses.forEach(function (e) { if (e.expense_id === id) exp = e; });
      if (!exp) return;
      var desc = prompt("Description:", exp.description);
      if (desc === null) return;
      var amt = prompt("Amount (PKR):", String(exp.amount));
      if (amt === null) return;
      var cat = prompt("Category:", exp.category);
      if (cat === null) return;
      var date = prompt("Date (YYYY-MM-DD):", exp.date);
      if (date === null) return;
      try {
        updateExpense(budget, id, { category: cat, description: desc, amount: amt, date: date });
        saveStore(store);
        renderBudgets();
      } catch (e) { alert(e.message); }
    });
  });

  detail.querySelectorAll("[data-del-expense]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!confirm("Delete this expense?")) return;
      deleteExpense(budget, btn.getAttribute("data-del-expense"));
      saveStore(store);
      renderBudgets();
    });
  });

  el("budget-report-btn").addEventListener("click", function () {
    var reportId = newReportId("budget");
    var s2 = monthlySummary(budget);
    var text = budgetReportText(budget, s2, reportId);
    store.reports.push({ report_id: reportId, kind: "budget", title: "Monthly Financial Report — " + budget.month + " (" + budget.budget_type + ")", generated_at: nowStamp(), text: text });
    saveStore(store);
    renderReports();
    downloadText("SmartLifePlanner_Budget_" + reportId + ".txt", text);
  });
}

/* -- Previous Reports UI ------------------------------------------------ */
function renderReports() {
  var tripsBox = el("saved-trips");
  if (!store.trips.length) {
    tripsBox.innerHTML = "<p>No saved trips yet. Plan a trip and confirm it to save it here.</p>";
  } else {
    var html = "<table><thead><tr><th>Destination</th><th>Trip</th><th>Total</th><th>Feasibility</th><th>Saved</th><th></th></tr></thead><tbody>";
    store.trips.forEach(function (t) {
      html += "<tr><td>" + esc(t.destination_name) + "</td>" +
              "<td>" + esc(t.travellers) + " travellers, " + esc(t.days) + " days, " + esc(t.nights) + " nights</td>" +
              "<td>" + formatPKR(t.cost_breakdown.total) + "</td>" +
              "<td>" + esc(t.feasibility) + "</td>" +
              "<td>" + esc(t.created_at) + "</td>" +
              '<td><button type="button" data-modify-trip="' + t.id + '">Modify</button> ' +
              '<button type="button" data-trip-report="' + t.id + '">Report (.txt)</button> ' +
              '<button type="button" data-del-trip="' + t.id + '">Delete</button></td></tr>';
    });
    html += "</tbody></table>";
    tripsBox.innerHTML = html;
    tripsBox.querySelectorAll("[data-modify-trip]").forEach(function (btn) {
      btn.addEventListener("click", function () { startModifyTrip(btn.getAttribute("data-modify-trip")); });
    });
    tripsBox.querySelectorAll("[data-trip-report]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var trip = null;
        store.trips.forEach(function (t) { if (t.id === btn.getAttribute("data-trip-report")) trip = t; });
        if (!trip) return;
        var reportId = newReportId("trip");
        var text = tripReportText(trip, reportId);
        store.reports.push({ report_id: reportId, kind: "trip", title: "Pakistan Trip Plan — " + trip.destination_name, generated_at: nowStamp(), text: text });
        saveStore(store);
        renderReports();
        downloadText("SmartLifePlanner_Trip_" + reportId + ".txt", text);
      });
    });
    tripsBox.querySelectorAll("[data-del-trip]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (!confirm("Delete this saved trip?")) return;
        var id = btn.getAttribute("data-del-trip");
        store.trips = store.trips.filter(function (t) { return t.id !== id; });
        saveStore(store);
        renderReports();
      });
    });
  }

  var reportsBox = el("report-records");
  if (!store.reports.length) {
    reportsBox.innerHTML = "<p>No reports generated yet.</p>";
  } else {
    var rhtml = "<table><thead><tr><th>Report ID</th><th>Report</th><th>Generated</th><th></th></tr></thead><tbody>";
    store.reports.forEach(function (r) {
      rhtml += "<tr><td>" + esc(r.report_id) + "</td><td>" + esc(r.title) + "</td><td>" + esc(r.generated_at) + "</td>" +
               '<td><button type="button" data-dl-report="' + esc(r.report_id) + '">Download (.txt)</button></td></tr>';
    });
    rhtml += "</tbody></table>";
    reportsBox.innerHTML = rhtml;
    reportsBox.querySelectorAll("[data-dl-report]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var rec = null;
        store.reports.forEach(function (r) { if (r.report_id === btn.getAttribute("data-dl-report")) rec = r; });
        if (rec) downloadText("SmartLifePlanner_" + rec.report_id + ".txt", rec.text);
      });
    });
  }
}

/* -- View switching ----------------------------------------------------- */
function switchView(name) {
  ["trip", "budget", "reports", "developer"].forEach(function (v) {
    el("view-" + v).style.display = v === name ? "block" : "none";
    el("nav-" + v).classList.toggle("active", v === name);
  });
  if (name === "budget") renderBudgets();
  if (name === "reports") renderReports();
}

/* -- Init --------------------------------------------------------------- */
function init() {
  optionList(el("trip-category-pref"), PREFERENCES, "Standard");
  optionList(el("trip-transport"), PREFERENCES, "Standard");
  optionList(el("trip-accommodation"), PREFERENCES, "Standard");
  optionList(el("trip-category"), ["Any"].concat(CATEGORIES), "Any");
  fillDestinationSelect();

  /* Demo pre-fill (README section I): Hunza, Islamabad, 4 travellers,
     5 days, 4 nights, Standard / Standard / Standard, budget 300,000. */
  setTripForm({
    destination_name: "Hunza", departure_city: "Islamabad", travellers: 4,
    days: 5, nights: 4, budget: 300000, travel_category: "Standard",
    transport_preference: "Standard", accommodation_preference: "Standard"
  });

  ["trip-category", "trip-destination", "trip-departure", "trip-travellers",
   "trip-days", "trip-nights", "trip-budget", "trip-category-pref",
   "trip-transport", "trip-accommodation"].forEach(function (id) {
    el(id).addEventListener("input", function () {
      if (id === "trip-category") fillDestinationSelect();
      recalculateTrip();
    });
    el(id).addEventListener("change", function () {
      if (id === "trip-category") fillDestinationSelect();
      recalculateTrip();
    });
  });

  el("trip-save").addEventListener("click", saveCurrentTrip);
  el("trip-confirm-modify").addEventListener("click", confirmModifyTrip);
  el("trip-cancel-modify").addEventListener("click", cancelModifyTrip);

  el("create-budget-btn").addEventListener("click", function () {
    try {
      var month = validateMonth(el("new-budget-month").value);
      var type = el("new-budget-type").value;
      var total = validatePositiveNumber(el("new-budget-total").value, "total_amount");
      for (var i = 0; i < store.budgets.length; i++) {
        if (store.budgets[i].month === month && store.budgets[i].budget_type === type) {
          throw new Error("A " + type + " budget for " + month + " already exists.");
        }
      }
      var budget = createBudget(month, type, total);
      store.budgets.push(budget);
      saveStore(store);
      showError("budget-error", null);
      openBudget(budget.budget_id);
    } catch (e) {
      showError("budget-error", e.message);
    }
  });

  ["nav-trip", "nav-budget", "nav-reports", "nav-developer"].forEach(function (id) {
    el(id).addEventListener("click", function () {
      switchView(id.replace("nav-", ""));
    });
  });

  recalculateTrip();
  renderReports();
  switchView("trip");
}

document.addEventListener("DOMContentLoaded", init);

}
