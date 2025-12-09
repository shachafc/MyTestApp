import streamlit as st
import random
# Ensure data.py is in the same folder and contains the 'questions_data' list
from data import questions_data 

def main():
    st.set_page_config(page_title="SecOps Engineer Prep", layout="wide")
    st.title("🛡️ Professional SecOps Engineer Prep")
    
    # --- Session State Initialization ---
    if 'quiz_questions' not in st.session_state:
        st.session_state.quiz_questions = []
    if 'current_q_index' not in st.session_state:
        st.session_state.current_q_index = 0
    if 'results' not in st.session_state:
        st.session_state.results = {}  
    if 'user_answers' not in st.session_state:
        st.session_state.user_answers = {} 
    if 'quiz_started' not in st.session_state:
        st.session_state.quiz_started = False
    if 'show_review' not in st.session_state:
        st.session_state.show_review = False
    if 'retry_mode' not in st.session_state:
        st.session_state.retry_mode = False
    # State to track if the explanation is currently visible for the active question
    if 'explanation_visible' not in st.session_state:
        st.session_state.explanation_visible = False

    # --- Sidebar: Configuration ---
    st.sidebar.header("⚙️ Quiz Configuration")
    
    mode = st.sidebar.radio("Select Mode:", ["Study Mode (Ordered)", "Simulation (Random)"])
    temp_questions = questions_data
    
    if mode == "Study Mode (Ordered)":
        domains = sorted(list(set([q['domain'] for q in questions_data])))
        selected_domain = st.sidebar.selectbox("Filter by Domain:", ["All"] + domains)
        if selected_domain != "All":
            temp_questions = [q for q in questions_data if q['domain'] == selected_domain]
    
    max_q = len(temp_questions)
    default_end = min(10, max_q)
    
    if max_q > 0:
        start_q, end_q = st.sidebar.slider(
            "Select Question Range:",
            min_value=1, 
            max_value=max_q, 
            value=(1, default_end)
        )
    else:
        start_q, end_q = 0, 0
        st.sidebar.warning("No questions available.")

    if st.sidebar.button("🚀 Start / Reset Quiz", type="primary"):
        final_list = temp_questions.copy()
        if mode == "Simulation (Random)":
            random.shuffle(final_list)
            count_needed = end_q - start_q + 1
            st.session_state.quiz_questions = final_list[:count_needed]
        else:
            st.session_state.quiz_questions = final_list[start_q-1 : end_q]
        
        st.session_state.results = {}
        st.session_state.user_answers = {}
        st.session_state.current_q_index = 0
        st.session_state.quiz_started = True
        st.session_state.show_review = False
        st.session_state.retry_mode = False
        st.session_state.explanation_visible = False
        st.rerun()

    if not st.session_state.quiz_started:
        st.info("👈 Please configure your settings in the sidebar and click **'Start / Reset Quiz'** to begin.")
        st.write(f"**Total Questions Available:** {len(questions_data)}")
        return

    # RETRY MODE BANNER
    if st.session_state.retry_mode:
        st.warning("🔄 **Retry Mode Active:** You are currently re-testing only the questions you missed previously.")

    quiz_data = st.session_state.quiz_questions
    total_q = len(quiz_data)
    
    if total_q == 0:
        st.warning("No questions match your criteria.")
        return

    # --- Helper: Grade Question ---
    def grade_question(idx):
        """Helper to capture inputs, grade correctness, and save to state."""
        q_item = quiz_data[idx]
        
        # Get Correct Answers
        clean_correct = q_item['correct'].replace(",", "").replace(" ", "")
        correct_list = list(clean_correct)
        is_multi = len(correct_list) > 1
        
        # Get User Selection from Widgets
        user_sel = []
        if is_multi:
            for opt_key in sorted(q_item['options'].keys()):
                # Checkbox key format: chk_{idx}_{opt_key}
                if st.session_state.get(f"chk_{idx}_{opt_key}", False):
                    user_sel.append(opt_key)
        else:
            # Radio key format: radio_{idx}
            sel = st.session_state.get(f"radio_{idx}", None)
            if sel:
                user_sel.append(sel)
        
        # Save User Answer
        st.session_state.user_answers[idx] = user_sel
        
        # Determine Correctness
        is_correct = sorted(user_sel) == sorted(correct_list)
        st.session_state.results[idx] = is_correct
        return is_correct, user_sel, correct_list

    # --- Navigation: Jump to Question ---
    questions_list = [f"Q{i+1}" for i in range(total_q)]
    if st.session_state.current_q_index >= total_q:
         st.session_state.current_q_index = 0
         
    selected_q_str = st.sidebar.selectbox(
        "Jump to Question:", 
        questions_list, 
        index=st.session_state.current_q_index,
        on_change=lambda: st.session_state.update(explanation_visible=False) # Hide explanation if jumping
    )
    # Sync jump dropdown
    new_index = int(selected_q_str.replace("Q", "")) - 1
    if new_index != st.session_state.current_q_index:
        st.session_state.current_q_index = new_index
        st.session_state.explanation_visible = False
        st.rerun()

    # --- Score Calculation ---
    correct_count = sum(1 for result in st.session_state.results.values() if result)
    attempted_count = len(st.session_state.results)
    
    if attempted_count > 0:
        score_pct = (correct_count / attempted_count) * 100
    else:
        score_pct = 0.0
    
    st.sidebar.divider()
    st.sidebar.header("📊 Scoreboard")
    st.sidebar.write(f"**Progress:** {attempted_count}/{total_q} Answered")
    st.sidebar.write(f"**Current Accuracy:** {score_pct:.1f}% ({correct_count}/{attempted_count} Correct)")
    
    if attempted_count > 0:
        if score_pct >= 80:
            st.sidebar.success("✅ STATUS: PASSING")
        else:
            st.sidebar.error("❌ STATUS: FAILING (Needs 80%)")
        st.sidebar.progress(score_pct / 100)
    else:
        st.sidebar.info("Answer a question to see your score.")

    # --- Quiz Finished View ---
    if attempted_count == total_q:
        st.divider()
        st.success("🎉 You have completed all questions in this set!")
        col_res1, col_res2 = st.columns([1, 1])
        with col_res1:
            if st.button("📝 Review Wrong Answers"):
                st.session_state.show_review = not st.session_state.show_review
        
        wrong_indices = [idx for idx, is_correct in st.session_state.results.items() if not is_correct]
        with col_res2:
            if len(wrong_indices) > 0:
                if st.button("🔄 Retry Failed Questions", type="primary"):
                    failed_questions = [quiz_data[i] for i in wrong_indices]
                    st.session_state.quiz_questions = failed_questions
                    st.session_state.results = {}
                    st.session_state.user_answers = {}
                    st.session_state.current_q_index = 0
                    st.session_state.show_review = False
                    st.session_state.retry_mode = True
                    st.session_state.explanation_visible = False
                    st.rerun()
            elif len(wrong_indices) == 0 and attempted_count > 0:
                st.button("🔄 Retry Failed Questions", disabled=True)

    if st.session_state.show_review:
        st.divider()
        st.subheader("❌ Wrong Answer Review")
        wrong_indices_review = [idx for idx, is_correct in st.session_state.results.items() if not is_correct]
        if not wrong_indices_review:
            st.balloons()
            st.write("🌟 **Perfect Score!**")
        else:
            for idx in sorted(wrong_indices_review):
                review_q = quiz_data[idx]
                user_choice = st.session_state.user_answers.get(idx, [])
                with st.expander(f"Question {idx+1}: {review_q['question'][:80]}...", expanded=True):
                    st.markdown(f"**Question:** {review_q['question']}")
                    st.markdown(f"**Your Answer:** {', '.join(user_choice)}")
                    st.markdown(f"**Correct Answer:** {review_q['correct']}")
                    st.info(f"**Explanation:** {review_q['explanation']}")
            st.divider()

    # --- Active Question Display ---
    q_index = st.session_state.current_q_index
    if q_index < len(quiz_data):
        q = quiz_data[q_index]
        st.progress((q_index + 1) / total_q)
        st.markdown(f"**Question {q_index + 1} of {total_q}** | *Original ID: {q['id']}*")
        st.subheader(f"Topic: {q['domain']}")
        st.markdown(f"### {q['question']}")

        # --- Inputs (No Form) ---
        clean_correct = q['correct'].replace(",", "").replace(" ", "")
        correct_answers = list(clean_correct)
        is_multiselect = len(correct_answers) > 1

        # Check if already answered in history
        already_answered = q_index in st.session_state.results

        # Widgets
        if is_multiselect:
            st.info("ℹ️ **Select all that apply** (Multiple Choice)")
            for key in sorted(q['options'].keys()):
                # If already answered, we can disable interaction or just leave them
                # Leaving enabled allows reviewing, but we won't re-grade if locked logic is desired.
                # Here we keep them enabled.
                st.checkbox(
                    f"{key}) {q['options'][key]}", 
                    key=f"chk_{q_index}_{key}"
                )
        else:
            st.radio(
                "Choose the best action:", 
                list(q['options'].keys()), 
                format_func=lambda x: f"{x}) {q['options'][x]}",
                key=f"radio_{q_index}",
                index=None if not already_answered else 0 # Trick to clear selection if needed, though session state persists
            )

        st.write("") # Spacer

        # --- Button Logic ---
        # 1. Check Answer Button
        if st.button("Check Answer"):
            grade_question(q_index)
            st.session_state.explanation_visible = True

        # Show Feedback/Explanation if Visible or Already Answered
        if st.session_state.explanation_visible or already_answered:
            res = st.session_state.results.get(q_index)
            if res is not None:
                if res:
                    st.success(f"✅ Correct! The answer is {', '.join(correct_answers)}.")
                else:
                    st.error(f"❌ Incorrect. The official answer is {q['correct']}.")
                st.info(f"**Explanation:** {q['explanation']}", icon="ℹ️")

    # --- Footer Navigation ---
    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("⬅️ Previous"):
            if st.session_state.current_q_index > 0:
                st.session_state.current_q_index -= 1
                st.session_state.explanation_visible = False
                st.rerun()

    with col3:
        # NEXT BUTTON LOGIC (Auto-Submit)
        if st.button("Next ➡️"):
            # 1. If not graded yet, grade it now (Auto-Submit)
            if q_index not in st.session_state.results:
                grade_question(q_index)
            
            # 2. Move to next
            if st.session_state.current_q_index < total_q - 1:
                st.session_state.current_q_index += 1
                st.session_state.explanation_visible = False
                st.rerun()

if __name__ == "__main__":
    main()
