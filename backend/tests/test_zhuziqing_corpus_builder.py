from scripts.build_zhuziqing_corpus import extract_passages_from_html


def test_extract_passages_from_html_keeps_body_paragraphs_before_license():
    html = """
    <div class="mw-parser-output">
      <div id="headerContainer"><p>作者：朱自清</p></div>
      <p><span style="display:inline-block">　</span>第一段正文。</p>
      <p>第二段正文，含有足够的中文内容。</p>
      <div class="licenseContainer"><p>本作品属于公有领域。</p></div>
    </div>
    """

    assert extract_passages_from_html(html) == ["第一段正文。", "第二段正文，含有足够的中文内容。"]


def test_extract_passages_from_html_ignores_nested_license_markup():
    html = """
    <div class="mw-parser-output">
      <p>正文。</p>
      <div class="licenseContainer"><div><p>授权说明。</p></div><p>更多授权说明。</p></div>
    </div>
    """

    assert extract_passages_from_html(html) == ["正文。"]


def test_extract_passages_from_html_drops_page_metadata_and_tiny_verse_fragments():
    html = """
    <div class="mw-parser-output">
      <p>这是可以用于检索的完整散文段落。</p>
      <p>1933年6月30日作。原载1933年9月1日《中学生》第37号</p>
      <p>安睡吧，</p>
      <p>圣陶兄：</p>
    </div>
    """

    assert extract_passages_from_html(html, drop_short=True) == ["这是可以用于检索的完整散文段落。"]
