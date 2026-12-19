"""One command reproduces everything: python run_all.py   (fixed seeds, fully offline)"""
import generate_data, pipeline, model, evaluate
if __name__ == "__main__":
    generate_data.main(); pipeline.run(); model.run(); evaluate.main()
    print("\nDone. Open viewer.html (it loads outputs/viz_data.js) -- no internet needed.")
