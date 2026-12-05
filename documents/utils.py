def num2words_indian(num):
    # Convert number to Indian currency word format
    try:
        num = int(float(num))
    except (ValueError, TypeError):
        return ""
        
    if num == 0:
        return "Zero"
        
    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
             "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    
    def helper(n):
        if n < 20:
            return units[n]
        elif n < 100:
            return tens[n // 10] + (" " + units[n % 10] if n % 10 != 0 else "")
        elif n < 1000:
            return units[n // 100] + " Hundred" + (" and " + helper(n % 100) if n % 100 != 0 else "")
        return ""

    words = []
    
    # Crores (10,00,00,000)
    if num >= 10000000:
        crores = num // 10000000
        words.append(helper(crores) + " Crore")
        num %= 10000000
        
    # Lakhs (1,00,000)
    if num >= 100000:
        lakhs = num // 100000
        words.append(helper(lakhs) + " Lakh")
        num %= 100000
        
    # Thousands (1,000)
    if num >= 1000:
        thousands = num // 1000
        words.append(helper(thousands) + " Thousand")
        num %= 1000
        
    # Hundreds/Tens/Units
    if num > 0:
        if len(words) > 0:
            words.append("and " + helper(num))
        else:
            words.append(helper(num))
            
    return " ".join(words)

def format_indian_currency(amount):
    # Format amount with Indian comma system (e.g. 2,42,400.00)
    try:
        amount_float = float(amount)
        # Separate integer and decimal parts
        s = f"{amount_float:.2f}"
        int_part, dec_part = s.split('.')
        
        # Reverse the integer part to format from right to left
        reversed_int = int_part[::-1]
        
        chunks = []
        # First group is 3 digits
        chunks.append(reversed_int[:3])
        # Subsequent groups are 2 digits
        remaining = reversed_int[3:]
        for i in range(0, len(remaining), 2):
            chunks.append(remaining[i:i+2])
            
        # Rejoin and reverse back
        formatted_int = ",".join(chunks)[::-1]
        return f"{formatted_int}.{dec_part}"
    except (ValueError, TypeError):
        return str(amount)
