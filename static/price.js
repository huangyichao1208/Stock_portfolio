// Fills in the price on the Buy and Sell pages when Get Current Price is clicked.
const symbolInput = document.getElementById("symbol");
const priceInput = document.getElementById("price");
const priceButton = document.getElementById("get-price");
const priceError = document.getElementById("price-error");

function clearPrice() {
  priceInput.value = "";
  priceError.textContent = "";
}

async function showPrice() {
  clearPrice();
  const symbol = symbolInput.value;
  let result;
  try {
    const query = new URLSearchParams({ symbol: symbol });
    const response = await fetch(`${priceButton.dataset.url}?${query}`);
    result = await response.json();
  } catch {
    result = { error: "The price could not be loaded. Please try again." };
  }
  // The stock may have changed while waiting, so this price may belong to the old one.
  if (symbolInput.value !== symbol) {
    return;
  }
  if (result.error) {
    priceError.textContent = result.error;
  } else {
    priceInput.value = result.price;
  }
}

priceButton.addEventListener("click", showPrice);
// A price for the previous stock would be misleading.
symbolInput.addEventListener("input", clearPrice);
