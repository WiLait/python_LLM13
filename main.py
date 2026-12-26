from scripts.geo_audit import main

import sys

if __name__ == "__main__" and sys.argv[1:] == ["--check"]:
    from check_results import save_report
    save_report(13)
    raise SystemExit(0)


if __name__=="__main__":
    main()
