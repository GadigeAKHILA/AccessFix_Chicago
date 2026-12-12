import streamlit as st
from backend import search_web
from reasoning import generate_answer

st.title("CityProof")
st.subheader("Your intelligent local research assistant")
st.info("Practice mode: simulated search and reasoning")

query = st.text_input("What would you like to find?")

if st.button("Search"):

    if not query.strip():
        st.warning("Please enter a question.")

    elif len(query.strip()) < 5:
        st.error("Question is too short.")

    else:
        try:
            results = search_web(query)

            if not results:
                st.warning("No matching results found.")

            else:
                answer = generate_answer(query, results)

                st.subheader("Generated Answer")
                st.write(answer)

                st.subheader("Supporting Sources")

                for i, result in enumerate(results, start=1):
                    st.write(f"[{i}] {result['title']}")
                    st.write(result["url"])
                    st.divider()

        except ConnectionError:
            st.error("Search service unavailable. Please try again.")
