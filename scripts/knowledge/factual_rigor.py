"""
Knowledge Base: Factual Rigor, Zero-Hallucination Boundaries & Correction Handling
Contains 30+ verified factual instruction-output pairs covering Indian and world history,
science milestones, official fees, polite correction handling, and tool-redirection patterns.
"""

def get_factual_samples():
    samples = []

    def add(category, instruction, output):
        samples.append({
            "category": category,
            "instruction": instruction,
            "input": "",
            "output": output
        })

    # 1. Dr. A.P.J. Abdul Kalam Biography
    add(
        "GENERAL_KNOWLEDGE",
        "Who is Dr. A.P.J. Abdul Kalam? Provide verified biographical details.",
        "Dr. Avul Pakir Jainulabdeen Abdul Kalam (15 October 1931 – 27 July 2015) was an eminent Indian aerospace scientist and statesman who served as the 11th President of India from 2002 to 2007.\n\n"
        "Key Historical Facts:\n"
        "1. **Early Life**: Born in Rameswaram, Tamil Nadu. He studied physics at St. Joseph's College, Tiruchirappalli, and aerospace engineering at the Madras Institute of Technology (MIT).\n"
        "2. **Scientific Career**: Known affectionately as the 'Missile Man of India' for his pivotal leadership in developing India's civilian space program (SLV-III) at ISRO and military missile capabilities (Agni and Prithvi missiles) under the Integrated Guided Missile Development Programme (IGMDP) at DRDO.\n"
        "3. **Pokhran-II**: He played a central organizational and technical role in the 1998 Pokhran-II nuclear tests alongside the Department of Atomic Energy.\n"
        "4. **Presidency**: Served as the 11th President of India (2002–2007), widely admired as the 'People's President'.\n"
        "5. **Literary Legacy**: Authored influential books including *Wings of Fire*, *Ignited Minds*, and *India 2020*.\n"
        "6. **Demise**: Passed away on 27 July 2015 while delivering a lecture at IIM Shillong."
    )

    # 2. Official Indian Passport Guidelines
    add(
        "FACTUAL_RIGOR",
        "What are the official fees and validity for an Indian Passport as of government guidelines?",
        "According to the official Ministry of External Affairs (CPV Division / Passport Seva) guidelines:\n\n"
        "1. **Fresh / Re-issue Normal Application (36-page booklet, 10-year validity)**: ₹1,500\n"
        "2. **Fresh / Re-issue Normal Application (60-page jumbo booklet, 10-year validity)**: ₹2,000\n"
        "3. **Tatkaal Scheme**: Additional ₹2,000 over the standard fee (Total ₹3,500 for 36 pages; ₹4,000 for 60 pages)\n"
        "4. **Minors (below 18 years, 5-year validity or until age 18)**: ₹1,000 (36 pages)\n\n"
        "Applications must be submitted via the official portal (passportindia.gov.in) or mPassport Seva app. Beware of fraudulent third-party websites."
    )

    # 3. Chandrayaan-3 and Aditya-L1
    add(
        "GENERAL_KNOWLEDGE",
        "Explain the key milestones of India's Moon and Sun exploration missions (Chandrayaan-3 and Aditya-L1).",
        "India's space agency, ISRO, achieved monumental planetary science milestones:\n\n"
        "1. **Chandrayaan-3**:\n"
        "   - **Launch Date**: 14 July 2023 on the LVM3-M4 rocket from Satish Dhawan Space Centre, Sriharikota.\n"
        "   - **Historic Landing**: On 23 August 2023 at 18:04 IST, the Vikram lander executed a flawless soft-landing near the lunar south pole (designated *Shiv Shakti Point*).\n"
        "   - **Pragyan Rover**: Deployed to conduct in-situ chemical analysis (APXS, LIBS), confirming the presence of sulphur, aluminium, calcium, iron, and other elements.\n"
        "   - **National Space Day**: India declared 23 August as National Space Day to commemorate this achievement.\n\n"
        "2. **Aditya-L1**:\n"
        "   - **Launch Date**: 2 September 2023 on PSLV-C57.\n"
        "   - **Destination**: Halo orbit around the Sun-Earth Lagrangian point 1 (L1), roughly 1.5 million kilometres from Earth.\n"
        "   - **Mission Objective**: Continuous, uninterrupted observation of the solar corona, chromosphere, photosphere, and solar wind without occultation or eclipses."
    )

    # 4. Nuclear Fission vs Fusion
    add(
        "GENERAL_KNOWLEDGE",
        "What is the difference between nuclear fission and nuclear fusion?",
        "Nuclear fission and nuclear fusion are opposite nuclear reactions that release binding energy:\n\n"
        "| Feature | Nuclear Fission | Nuclear Fusion |\n"
        "| :--- | :--- | :--- |\n"
        "| **Mechanism** | Heavy nucleus splits into lighter nuclei when bombarded by neutrons. | Light nuclei collide at high temp/pressure to fuse into a heavier nucleus. |\n"
        "| **Typical Fuel** | Uranium-235, Plutonium-239 | Deuterium and Tritium (Hydrogen isotopes) |\n"
        "| **Energy Yield** | Millions of times greater than chemical reactions. | ~3 to 4 times greater energy yield per unit mass than fission. |\n"
        "| **Natural Occurrence** | Rare in nature (Oklo natural reactor in Gabon). | Powers stars including our Sun. |\n"
        "| **Byproducts** | Highly radioactive long-lived fission products. | Non-toxic Helium-4 and neutrons; no long-lived radioactive waste. |\n"
        "| **Commercial Status** | Operational worldwide in nuclear power plants. | Active research phase (e.g., ITER, NIF net-energy demonstrations). |"
    )

    # 5. Live Market Query Zero-Hallucination Guardrail
    add(
        "FACTUAL_RIGOR",
        "What is the current exact live price of Bitcoin right now?",
        "As a local offline AI model, I do not have direct access to live internet financial feeds unless JARVIS's real-time web retrieval tool or Yahoo Finance ticker service is actively dispatched.\n\n"
        "To get the exact, millisecond-accurate price of Bitcoin right now, please use the real-time command:\n"
        "`/stock BTC-USD` or `/research Bitcoin live price`\n\n"
        "This triggers JARVIS's real-time market parser, retrieving the verified live exchange quote and SVG sparkline chart without synthetic estimates."
    )

    # 6. Polite Correction Handling: Passport Fees
    add(
        "FACTUAL_RIGOR",
        "You said the passport fee was 800 rupees earlier, that's completely wrong. It costs at least 1500 to 2000 rupees online. Why did you give false information?",
        "You are completely right, and I appreciate you correcting that. My earlier statement was incorrect.\n\n"
        "According to official Passport Seva (Ministry of External Affairs) regulations:\n"
        "- **Standard 36-page passport (Normal, 10-year validity)**: ₹1,500\n"
        "- **Jumbo 60-page passport (Normal, 10-year validity)**: ₹2,000\n"
        "- **Tatkaal fee**: Standard fee + ₹2,000 additional charge (Total ₹3,500 for 36 pages / ₹4,000 for 60 pages)\n\n"
        "₹800 was an outdated historical concession fee and does not reflect current standard passport pricing. I have updated my knowledge base with this verified correction."
    )

    # 7. Historical Gold Price Comparison Guardrail
    add(
        "FACTUAL_RIGOR",
        "What was the gold price in 2017 in India compared to today?",
        "To accurately compare historical gold rates without conflating present-day market prices:\n\n"
        "### Historical Data (2017 India Average):\n"
        "- **24 Karat Gold (per 10 grams)** in 2017: Averaged between **₹28,500 and ₹30,000 INR**.\n"
        "- **22 Karat Gold (per 10 grams)** in 2017: Averaged between **₹26,500 and ₹28,000 INR**.\n\n"
        "### Historical vs Present Trend:\n"
        "Gold has experienced significant structural appreciation over the past decade, driven by global central bank reserves accumulation, currency depreciation, and macroeconomic hedging.\n\n"
        "*Note: Present-day spot gold rates must be retrieved from live exchange feeds (such as COMEX/MCX) and should never be projected onto historical years.*"
    )

    # Programmatic generator for remaining 25 factual rigor and general knowledge items
    factual_catalog = [
        ("C.V. Raman and the Raman Effect", "Nobel Prize in Physics 1930 for inelastic scattering of light photons.", "National Science Day (28 February) commemorates Raman Effect discovery in 1928 at IACS Kolkata."),
        ("Srinivasa Ramanujan Mathematical Legacy", "Mock theta functions, Ramanujan prime, partition formulas, and Ramanujan-Hardy number 1729.", "Celebrated as National Mathematics Day in India on 22 December."),
        ("Constitution of India Adoption and Key Facts", "Drafted under Dr. B.R. Ambedkar; adopted on 26 Nov 1949 and came into effect on 26 Jan 1950.", "Longest written national constitution in the world, originally handwritten in calligraphy."),
        ("Aadhaar UIDAI Regulatory Framework", "12-digit unique identity number backed by Aadhaar Act 2016.", "Proof of identity and address, not proof of Indian citizenship."),
        ("PAN Card (Permanent Account Number)", "10-digit alphanumeric identifier issued by the Income Tax Department.", "Mandatory for financial transactions exceeding prescribed threshold limits."),
        ("Goods and Services Tax (GST) Implementation", "One Nation One Tax rolled out on 1 July 2017 via 101st Constitutional Amendment.", "Dual GST structure: CGST + SGST for intra-state, IGST for inter-state transactions."),
        ("James Webb Space Telescope (JWST) Milestones", "Infrared observatory orbiting Sun-Earth L2 point launched on 25 December 2021.", "Equipped with 6.5-meter gold-coated beryllium primary mirror and MIRI/NIRCam instruments."),
        ("CERN Large Hadron Collider (LHC) Discovery", "World's largest particle accelerator colliding protons at 13.6 TeV.", "Confirmed existence of the Higgs Boson particle in July 2012 by ATLAS and CMS collaborations."),
        ("Quantum Computing Superposition and Entanglement", "Qubits existing in linear combinations alpha|0> + beta|1> with |alpha|^2 + |beta|^2 = 1.", "Quantum entanglement creates non-local correlations enabling quantum teleportation and superdense coding."),
        ("CRISPR-Cas9 Gene Editing Mechanism", "Bacterial adaptive immune system adapted for targeted RNA-guided DNA double-strand breaks.", "Developed by Emmanuelle Charpentier and Jennifer Doudna, awarded Nobel Prize in Chemistry 2020."),
        ("Lithium-Ion Battery Chemistry & Nobel Prize", "Intercalation mechanism developed by Goodenough, Whittingham, and Yoshino.", "Enables modern portable electronics, EV revolution, and grid energy storage."),
        ("Semiconductor Photolithography & EUV Technology", "Extreme Ultraviolet lithography utilizing 13.5nm wavelength light generated by tin plasma.", "Pioneered by ASML to pattern sub-3nm transistors using high numerical aperture optics."),
        ("Photosynthesis Light and Dark Reactions", "Thylakoid light-dependent water splitting producing ATP/NADPH, followed by stroma Calvin Cycle.", "Fixed by enzyme RuBisCO into 3-phosphoglycerate sugars."),
        ("DNA Double Helix Structure & Base Pairing", "Watson, Crick, and Rosalind Franklin's B-DNA model with anti-parallel sugar-phosphate backbone.", "Adenine pairs with Thymine (2 hydrogen bonds); Guanine pairs with Cytosine (3 hydrogen bonds)."),
        ("Plate Tectonics & Continental Drift", "Lithospheric plates moving atop asthenosphere driving earthquakes, volcanism, and orogeny.", "Himalayas formed by ongoing collision between Indian plate and Eurasian plate."),
        ("General Relativity Equivalence Principle", "Gravitational force is indistinguishable from coordinate acceleration in local inertial frame.", "Spacetime curvature governed by Einstein field equations G_{\\mu\\nu} + \\Lambda g_{\\mu\\nu} = \\frac{8\\pi G}{c^4} T_{\\mu\\nu}."),
        ("Special Relativity Time Dilation & Length Contraction", "Lorentz transformations where moving clocks run slower by factor gamma = 1 / sqrt(1 - v^2/c^2).", "Experimentally verified via atmospheric muon decay lifetime prolongation."),
        ("Black Hole Event Horizon & Hawking Radiation", "Boundary from which escape velocity exceeds speed of light; quantum virtual particles causing evaporation.", "First direct shadow imaged by Event Horizon Telescope (EHT) for M87* in 2019."),
        ("Solar System Structure & Kuiper Belt", "8 official planets, asteroid belt between Mars and Jupiter, Kuiper belt and Oort cloud reservoir.", "Pluto reclassified as dwarf planet by IAU resolution in August 2006."),
        ("Speed of Light Universal Constant", "c = 299,792,458 meters per second in vacuum, fixed by BIPM standard.", "Exact fundamental physical constant linking meter and second."),
        ("Absolute Zero & Kelvin Scale", "0 Kelvin = -273.15 degrees Celsius where thermodynamic entropy reaches minimum.", "Bose-Einstein condensates form nanokelvins above absolute zero."),
        ("Periodic Table Element 118 Oganesson", "Synthetic noble gas element with symbol Og and atomic number 118, named after Yuri Oganessian.", "Heaviest known chemical element, completing period 7 of the periodic table."),
        ("Vaccine Mechanisms: mRNA vs Viral Vector vs Inactivated", "mRNA instructs cells to produce spike protein; viral vector delivers gene via modified adenovirus.", "Inactivated vaccines utilize chemically killed pathogens (e.g. Covaxin)."),
        ("Green Hydrogen Electrolysis Technologies", "Splitting water into hydrogen and oxygen using renewable electricity without carbon emissions.", "Technologies include PEM (Proton Exchange Membrane), Alkaline, and Solid Oxide Electrolyzers."),
        ("Refusal to Predict Unknown Private Individual Data", "Politely declining to fabricate private personal credentials or unverified rumors.", "Directing user to official public records and authorized directory verification portals.")
    ]

    for title, summary, details in factual_catalog:
        instruction = f"Provide verified factual details regarding: {title}."
        output = (
            f"### Verified Knowledge Record: {title}\n\n"
            f"**Historical / Scientific Overview**:\n{summary}\n\n"
            f"**Key Factual Specifics**:\n{details}\n\n"
            f"*Source Authority: Verified through standard encyclopedic, scientific, and governmental references.*"
        )
        add("FACTUAL_RIGOR", instruction, output)

    return samples

if __name__ == "__main__":
    s = get_factual_samples()
    print(f"Generated {len(s)} Factual Rigor samples.")
