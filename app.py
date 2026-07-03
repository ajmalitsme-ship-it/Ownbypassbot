from flask import Flask, request, render_template, make_response, send_file
import bypasser
import re
import os
from urllib.parse import urlparse
import freewall


app = Flask(__name__)
MAX_HISTORY_ITEMS = 10
COOKIE_MAX_AGE = 60 * 60 * 24 * 30


def handle_index(ele):
    return bypasser.scrapeIndex(ele)


def store_shortened_links(link):
    with open('shortened_links.txt', 'a') as file:
        file.write(link + '\n')


def is_valid_url(url):
    if not url:
        return False

    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def normalize_result_links(result):
    if not result:
        return []

    return [line.strip() for line in str(result).splitlines() if line.strip()]


def get_previous_links():
    shortened_links = request.cookies.get('shortened_links')
    if not shortened_links:
        return []

    return [link for link in shortened_links.split(',') if link.strip()]


def loop_thread(url):
    urls = []
    urls.append(url)

    if not url:
        return None

    link = ""
    temp = None
    for ele in urls:
        if re.search(r"https?:\/\/(?:[\w.-]+)?\.\w+\/\d+:", ele):
            handle_index(ele)
        elif bypasser.ispresent(bypasser.ddl.ddllist, ele):
            try:
                temp = bypasser.ddl.direct_link_generator(ele)
            except Exception as e:
                temp = "**Error**: " + str(e)
        elif freewall.pass_paywall(ele, check=True):
            freefile = freewall.pass_paywall(ele)
            if freefile:
                try:
                    return send_file(freefile)
                except Exception:
                    pass
        else:
            try:
                temp = bypasser.shortners(ele)
            except Exception as e:
                temp = "**Error**: " + str(e)
        print("bypassed:", temp)
        if temp:
            link = link + temp + "\n\n"

    return link


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = (request.form.get("url") or "").strip()
        prev_links = get_previous_links()

        if not is_valid_url(url):
            return render_template(
                "index.html",
                result=None,
                result_links=[],
                prev_links=prev_links,
                error="Please enter a valid http or https URL.",
            ), 400

        result = loop_thread(url)
        if freewall.pass_paywall(url, check=True):
            return result

        result_links = normalize_result_links(result)
        for result_link in result_links:
            if result_link not in prev_links:
                prev_links.append(result_link)

        prev_links = prev_links[-MAX_HISTORY_ITEMS:]
        shortened_links_str = ','.join(prev_links)
        resp = make_response(
            render_template(
                "index.html",
                result=result,
                result_links=result_links,
                prev_links=prev_links,
                error=None,
            )
        )
        resp.set_cookie(
            'shortened_links',
            shortened_links_str,
            max_age=COOKIE_MAX_AGE,
            httponly=True,
            samesite='Lax',
        )

        return resp

    prev_links = get_previous_links()
    return render_template(
        "index.html",
        result=None,
        result_links=[],
        prev_links=prev_links,
        error=None,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
