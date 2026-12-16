from app.services.jsonld import extract_product_jsonld


def test_extracts_product_offer_from_jsonld():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Product",
      "name": "Example washing machine",
      "brand": {"@type": "Brand", "name": "Example"},
      "model": "WM-100",
      "gtin13": "1234567890123",
      "offers": {
        "@type": "Offer",
        "price": "1299.90",
        "priceCurrency": "AZN",
        "availability": "https://schema.org/InStock"
      }
    }
    </script></head></html>
    """
    result = extract_product_jsonld(html)
    assert len(result) == 1
    assert result[0]["name"] == "Example washing machine"
    assert result[0]["brand"] == "Example"
    assert result[0]["model"] == "WM-100"
    assert result[0]["offers"][0]["price"].as_tuple().exponent == -1
    assert result[0]["offers"][0]["currency"] == "AZN"


def test_ignores_malformed_jsonld_and_non_product_nodes():
    html = """
    <script type="application/ld+json">{broken</script>
    <script type="application/ld+json">{"@type":"Organization","name":"Shop"}</script>
    """
    assert extract_product_jsonld(html) == []


def test_does_not_accept_invalid_or_negative_prices():
    html = """
    <script type="application/ld+json">
    {"@type":"Product","name":"Bad","offers":[
      {"price":"-10","priceCurrency":"AZN"},
      {"price":"unknown","priceCurrency":"AZN"}
    ]}
    </script>
    """
    result = extract_product_jsonld(html)
    assert result == [{"name":"Bad","brand":None,"model":None,"gtin":None,
                       "sku":None,"url":None,"image":None,"offers":[]}]
